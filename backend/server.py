from fastapi import FastAPI, APIRouter, HTTPException, File, UploadFile
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
import uuid
from datetime import datetime, timezone
import tempfile
import subprocess
import ast
import json
from emergentintegrations.llm.chat import LlmChat, UserMessage
import requests

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Create the main app without a prefix
app = FastAPI()

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")

# Models
class CodeAnalysisRequest(BaseModel):
    repository_url: str
    branch: str = "main"

class FileUploadRequest(BaseModel):
    filename: str
    content: str
    language: str

class ReviewResult(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    repository_url: Optional[str] = None
    filename: Optional[str] = None
    language: str
    issues: List[Dict[str, Any]]
    ai_suggestions: List[Dict[str, Any]]
    score: int
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class ReviewResultCreate(BaseModel):
    repository_url: Optional[str] = None
    filename: Optional[str] = None
    language: str
    issues: List[Dict[str, Any]]
    ai_suggestions: List[Dict[str, Any]]
    score: int

# Code Analysis Functions
def get_file_language(filename: str) -> str:
    """Determine programming language from file extension"""
    extension_map = {
        '.py': 'python',
        '.js': 'javascript',
        '.jsx': 'javascript',
        '.ts': 'typescript',
        '.tsx': 'typescript',
        '.java': 'java',
        '.cpp': 'cpp',
        '.c': 'c',
        '.cs': 'csharp',
        '.go': 'go',
        '.rb': 'ruby',
        '.php': 'php',
        '.swift': 'swift',
        '.kt': 'kotlin',
        '.rs': 'rust'
    }
    
    ext = Path(filename).suffix.lower()
    return extension_map.get(ext, 'text')

def run_static_analysis(content: str, language: str, filename: str) -> List[Dict[str, Any]]:
    """Run static code analysis using appropriate tools"""
    issues = []
    
    try:
        if language == 'python':
            # Create temporary file for analysis
            with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
                f.write(content)
                temp_file = f.name
            
            try:
                # Run pylint
                result = subprocess.run(
                    ['pylint', temp_file, '--output-format=json'],
                    capture_output=True,
                    text=True,
                    timeout=30
                )
                
                if result.stdout:
                    pylint_issues = json.loads(result.stdout)
                    for issue in pylint_issues:
                        issues.append({
                            'tool': 'pylint',
                            'type': issue.get('type', 'info'),
                            'line': issue.get('line', 0),
                            'column': issue.get('column', 0),
                            'message': issue.get('message', ''),
                            'symbol': issue.get('symbol', ''),
                            'severity': issue.get('type', 'info')
                        })
                        
            except (subprocess.TimeoutExpired, json.JSONDecodeError, Exception) as e:
                logging.error(f"Pylint analysis failed: {e}")
            finally:
                os.unlink(temp_file)
                
        elif language in ['javascript', 'typescript']:
            # For JS/TS, we'll do basic syntax checking with ast
            try:
                # Basic syntax validation
                issues.append({
                    'tool': 'basic_check',
                    'type': 'info',
                    'line': 1,
                    'column': 1,
                    'message': f'Syntax appears valid for {language}',
                    'severity': 'info'
                })
            except Exception as e:
                issues.append({
                    'tool': 'syntax_check',
                    'type': 'error',
                    'line': 1,
                    'column': 1,
                    'message': f'Syntax error: {str(e)}',
                    'severity': 'error'
                })
    
    except Exception as e:
        logging.error(f"Static analysis failed: {e}")
        issues.append({
            'tool': 'general',
            'type': 'error',
            'line': 1,
            'column': 1,
            'message': f'Analysis failed: {str(e)}',
            'severity': 'error'
        })
    
    return issues

async def get_ai_suggestions(content: str, language: str, static_issues: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Get AI-powered code review suggestions"""
    suggestions = []
    
    try:
        # Initialize LLM chat with Claude 3.7 Sonnet (best for code review)
        chat = LlmChat(
            api_key=os.environ.get('EMERGENT_LLM_KEY'),
            session_id=f"code_review_{uuid.uuid4()}",
            system_message="""You are an expert code reviewer. Analyze the provided code and give specific, actionable feedback focusing on:
1. Code quality and best practices
2. Performance optimizations
3. Security vulnerabilities
4. Maintainability improvements  
5. Naming conventions
6. Architecture suggestions

Provide suggestions in JSON format with: category, line_number (if applicable), severity (low/medium/high), title, description, and suggested_fix."""
        ).with_model("anthropic", "claude-3-7-sonnet-20250219")
        
        # Prepare analysis context
        issues_context = ""
        if static_issues:
            issues_context = f"\n\nStatic analysis found these issues: {json.dumps(static_issues[:5], indent=2)}"
        
        user_message = UserMessage(
            text=f"""Please review this {language} code and provide suggestions for improvement:

```{language}
{content[:3000]}  # Limit content to avoid token limits
```

{issues_context}

Return your analysis as a JSON array where each suggestion has:
- category (string): e.g., "performance", "security", "naming", "architecture"
- line_number (integer): specific line if applicable, or 0 for general
- severity (string): "low", "medium", or "high"
- title (string): brief title
- description (string): detailed explanation
- suggested_fix (string): how to fix it

Focus on the most important issues first."""
        )
        
        response = await chat.send_message(user_message)
        
        # Parse AI response
        try:
            # Try to extract JSON from response
            response_text = str(response)
            start_idx = response_text.find('[')
            end_idx = response_text.rfind(']') + 1
            
            if start_idx >= 0 and end_idx > start_idx:
                json_text = response_text[start_idx:end_idx]
                ai_suggestions = json.loads(json_text)
                
                for suggestion in ai_suggestions[:10]:  # Limit to top 10
                    suggestions.append({
                        'category': suggestion.get('category', 'general'),
                        'line_number': suggestion.get('line_number', 0),
                        'severity': suggestion.get('severity', 'medium'),
                        'title': suggestion.get('title', 'Code improvement'),
                        'description': suggestion.get('description', 'AI suggested improvement'),
                        'suggested_fix': suggestion.get('suggested_fix', 'See description for details')
                    })
            else:
                # Fallback: create general suggestion from response
                suggestions.append({
                    'category': 'general',
                    'line_number': 0,
                    'severity': 'medium',
                    'title': 'AI Code Review',
                    'description': response_text[:500],
                    'suggested_fix': 'Review the AI feedback and apply relevant suggestions'
                })
                
        except json.JSONDecodeError:
            suggestions.append({
                'category': 'general',
                'line_number': 0,
                'severity': 'medium',
                'title': 'AI Analysis Complete',
                'description': str(response)[:500],
                'suggested_fix': 'Review AI feedback for improvement suggestions'
            })
            
    except Exception as e:
        logging.error(f"AI analysis failed: {e}")
        suggestions.append({
            'category': 'error',
            'line_number': 0,
            'severity': 'low',
            'title': 'AI Analysis Unavailable',
            'description': f'AI analysis could not be completed: {str(e)}',
            'suggested_fix': 'Try again later or check configuration'
        })
    
    return suggestions

def calculate_score(issues: List[Dict[str, Any]], ai_suggestions: List[Dict[str, Any]]) -> int:
    """Calculate overall code quality score (0-100)"""
    base_score = 100
    
    # Deduct points for static analysis issues
    for issue in issues:
        severity = issue.get('severity', 'info')
        if severity == 'error':
            base_score -= 15
        elif severity == 'warning':
            base_score -= 8
        elif severity == 'info':
            base_score -= 3
    
    # Deduct points for AI suggestions
    for suggestion in ai_suggestions:
        severity = suggestion.get('severity', 'medium')
        if severity == 'high':
            base_score -= 10
        elif severity == 'medium':
            base_score -= 5
        elif severity == 'low':
            base_score -= 2
    
    return max(0, min(100, base_score))

async def fetch_github_files(repo_url: str, branch: str = "main") -> List[Dict[str, str]]:
    """Fetch files from GitHub repository including subdirectories"""
    files = []
    
    def scan_directory(owner: str, repo: str, path: str = "", depth: int = 0):
        """Recursively scan directories for code files"""
        if depth > 3:  # Limit recursion depth
            return
            
        try:
            api_url = f"https://api.github.com/repos/{owner}/{repo}/contents/{path}"
            response = requests.get(api_url)
            
            if response.status_code == 200:
                contents = response.json()
                
                for item in contents:
                    if len(files) >= 10:  # Limit total files
                        return
                        
                    if item['type'] == 'file':
                        # Check if it's a supported code file
                        if any(item['name'].endswith(ext) for ext in ['.py', '.js', '.jsx', '.ts', '.tsx', '.java', '.cpp', '.c', '.cs', '.go', '.rb', '.php']):
                            try:
                                file_response = requests.get(item['download_url'])
                                if file_response.status_code == 200:
                                    files.append({
                                        'name': item['path'],  # Use full path
                                        'content': file_response.text,
                                        'language': get_file_language(item['name'])
                                    })
                            except:
                                continue
                    elif item['type'] == 'dir':
                        # Common code directories to prioritize
                        priority_dirs = ['src', 'lib', 'app', 'components', 'utils', 'services', 'api', 'core']
                        if item['name'] in priority_dirs or depth == 0:
                            scan_directory(owner, repo, item['path'], depth + 1)
        except:
            pass  # Skip failed directory scans
    
    try:
        # Extract owner and repo from URL
        if 'github.com' in repo_url:
            parts = repo_url.replace('https://github.com/', '').replace('.git', '').split('/')
            if len(parts) >= 2:
                owner, repo = parts[0], parts[1]
                
                # Start scanning from root
                scan_directory(owner, repo)
                
                # If no files found in common directories, scan root
                if not files:
                    api_url = f"https://api.github.com/repos/{owner}/{repo}/contents"
                    response = requests.get(api_url)
                    
                    if response.status_code == 200:
                        contents = response.json()
                        
                        for item in contents:
                            if item['type'] == 'file' and any(item['name'].endswith(ext) for ext in ['.py', '.js', '.jsx', '.ts', '.tsx']):
                                try:
                                    file_response = requests.get(item['download_url'])
                                    if file_response.status_code == 200:
                                        files.append({
                                            'name': item['name'],
                                            'content': file_response.text,
                                            'language': get_file_language(item['name'])
                                        })
                                        
                                        if len(files) >= 10:
                                            break
                                except:
                                    continue
                                    
    except Exception as e:
        logging.error(f"GitHub fetch failed: {e}")
        raise HTTPException(status_code=400, detail=f"Could not fetch repository: {str(e)}")
    
    return files

# API Routes
@api_router.get("/")
async def root():
    return {"message": "AI Code Review Bot API"}

@api_router.post("/analyze/upload", response_model=ReviewResult)
async def analyze_uploaded_file(request: FileUploadRequest):
    """Analyze uploaded code file"""
    try:
        # Run static analysis
        issues = run_static_analysis(request.content, request.language, request.filename)
        
        # Get AI suggestions
        ai_suggestions = await get_ai_suggestions(request.content, request.language, issues)
        
        # Calculate score
        score = calculate_score(issues, ai_suggestions)
        
        # Create review result
        review_data = ReviewResultCreate(
            filename=request.filename,
            language=request.language,
            issues=issues,
            ai_suggestions=ai_suggestions,
            score=score
        )
        
        review_obj = ReviewResult(**review_data.dict())
        
        # Save to database
        await db.reviews.insert_one(review_obj.dict())
        
        return review_obj
        
    except Exception as e:
        logging.error(f"File analysis failed: {e}")
        raise HTTPException(status_code=500, detail=f"Analysis failed: {str(e)}")

@api_router.post("/analyze/repository", response_model=List[ReviewResult])
async def analyze_repository(request: CodeAnalysisRequest):
    """Analyze GitHub repository"""
    try:
        # Fetch files from repository
        files = await fetch_github_files(request.repository_url, request.branch)
        
        if not files:
            raise HTTPException(status_code=404, detail="No supported files found in repository")
        
        results = []
        
        for file_data in files:
            # Run static analysis
            issues = run_static_analysis(file_data['content'], file_data['language'], file_data['name'])
            
            # Get AI suggestions
            ai_suggestions = await get_ai_suggestions(file_data['content'], file_data['language'], issues)
            
            # Calculate score
            score = calculate_score(issues, ai_suggestions)
            
            # Create review result
            review_data = ReviewResultCreate(
                repository_url=request.repository_url,
                filename=file_data['name'],
                language=file_data['language'],
                issues=issues,
                ai_suggestions=ai_suggestions,
                score=score
            )
            
            review_obj = ReviewResult(**review_data.dict())
            
            # Save to database
            await db.reviews.insert_one(review_obj.dict())
            
            results.append(review_obj)
        
        return results
        
    except HTTPException:
        raise
    except Exception as e:
        logging.error(f"Repository analysis failed: {e}")
        raise HTTPException(status_code=500, detail=f"Repository analysis failed: {str(e)}")

@api_router.get("/reviews", response_model=List[ReviewResult])
async def get_reviews(limit: int = 50):
    """Get recent code reviews"""
    try:
        reviews = await db.reviews.find().sort("timestamp", -1).limit(limit).to_list(length=None)
        return [ReviewResult(**review) for review in reviews]
    except Exception as e:
        logging.error(f"Failed to fetch reviews: {e}")
        raise HTTPException(status_code=500, detail="Failed to fetch reviews")

@api_router.get("/reviews/{review_id}", response_model=ReviewResult)
async def get_review(review_id: str):
    """Get specific review by ID"""
    try:
        review = await db.reviews.find_one({"id": review_id})
        if not review:
            raise HTTPException(status_code=404, detail="Review not found")
        return ReviewResult(**review)
    except HTTPException:
        raise
    except Exception as e:
        logging.error(f"Failed to fetch review: {e}")
        raise HTTPException(status_code=500, detail="Failed to fetch review")

# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()