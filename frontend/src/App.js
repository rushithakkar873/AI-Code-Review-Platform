import React, { useState, useEffect } from 'react';
import './App.css';
import axios from 'axios';
import { Card, CardContent, CardHeader, CardTitle } from './components/ui/card';
import { Button } from './components/ui/button';
import { Input } from './components/ui/input';
import { Textarea } from './components/ui/textarea';
import { Badge } from './components/ui/badge';
import { Tabs, TabsContent, TabsList, TabsTrigger } from './components/ui/tabs';
import { Alert, AlertDescription } from './components/ui/alert';
import { Separator } from './components/ui/separator';
import { Progress } from './components/ui/progress';
import { 
  Github, 
  Upload, 
  Code, 
  CheckCircle, 
  AlertTriangle, 
  XCircle, 
  Star,
  Bug,
  Lightbulb,
  Clock,
  FileText
} from 'lucide-react';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

const App = () => {
  const [activeTab, setActiveTab] = useState('upload');
  const [repoUrl, setRepoUrl] = useState('');
  const [branch, setBranch] = useState('main');
  const [fileContent, setFileContent] = useState('');
  const [fileName, setFileName] = useState('');
  const [language, setLanguage] = useState('javascript');
  const [loading, setLoading] = useState(false);
  const [results, setResults] = useState([]);
  const [error, setError] = useState('');
  const [recentReviews, setRecentReviews] = useState([]);

  useEffect(() => {
    fetchRecentReviews();
  }, []);

  const fetchRecentReviews = async () => {
    try {
      const response = await axios.get(`${API}/reviews?limit=10`);
      setRecentReviews(response.data);
    } catch (err) {
      console.error('Failed to fetch recent reviews:', err);
    }
  };

  const analyzeRepository = async () => {
    if (!repoUrl.trim()) {
      setError('Please enter a repository URL');
      return;
    }

    setLoading(true);
    setError('');
    setResults([]);

    try {
      const response = await axios.post(`${API}/analyze/repository`, {
        repository_url: repoUrl,
        branch: branch
      });
      
      setResults(response.data);
      fetchRecentReviews(); // Refresh recent reviews
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to analyze repository');
    } finally {
      setLoading(false);
    }
  };

  const analyzeFile = async () => {
    if (!fileContent.trim() || !fileName.trim()) {
      setError('Please provide both filename and content');
      return;
    }

    setLoading(true);
    setError('');
    setResults([]);

    try {
      const response = await axios.post(`${API}/analyze/upload`, {
        filename: fileName,
        content: fileContent,
        language: language
      });
      
      setResults([response.data]);
      fetchRecentReviews(); // Refresh recent reviews
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to analyze file');
    } finally {
      setLoading(false);
    }
  };

  const getSeverityColor = (severity) => {
    switch (severity) {
      case 'error':
      case 'high':
        return 'destructive';
      case 'warning':
      case 'medium':
        return 'yellow';
      case 'info':
      case 'low':
        return 'secondary';
      default:
        return 'secondary';
    }
  };

  const getSeverityIcon = (severity) => {
    switch (severity) {
      case 'error':
      case 'high':
        return <XCircle className="h-4 w-4" />;
      case 'warning':
      case 'medium':
        return <AlertTriangle className="h-4 w-4" />;
      case 'info':
      case 'low':
        return <CheckCircle className="h-4 w-4" />;
      default:
        return <CheckCircle className="h-4 w-4" />;
    }
  };

  const getScoreColor = (score) => {
    if (score >= 80) return 'text-green-600';
    if (score >= 60) return 'text-yellow-600';
    return 'text-red-600';
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-50 to-blue-50">
      <div className="container mx-auto px-4 py-8">
        {/* Header */}
        <div className="text-center mb-12">
          <div className="flex items-center justify-center mb-4">
            <div className="p-3 bg-gradient-to-r from-blue-600 to-purple-600 rounded-2xl">
              <Code className="h-8 w-8 text-white" />
            </div>
          </div>
          <h1 className="text-4xl font-bold bg-gradient-to-r from-blue-600 to-purple-600 bg-clip-text text-transparent mb-4">
            AI Code Review Bot
          </h1>
          <p className="text-lg text-gray-600 max-w-2xl mx-auto">
            Powered by advanced AI and static analysis tools to provide comprehensive code reviews, 
            security analysis, and improvement suggestions for your projects.
          </p>
        </div>

        {/* Main Content */}
        <div className="max-w-7xl mx-auto">
          <Tabs value={activeTab} onValueChange={setActiveTab} className="space-y-8">
            <TabsList className="grid w-full grid-cols-3 max-w-md mx-auto">
              <TabsTrigger value="upload" className="flex items-center gap-2">
                <Upload className="h-4 w-4" />
                Upload File
              </TabsTrigger>
              <TabsTrigger value="repository" className="flex items-center gap-2">
                <Github className="h-4 w-4" />
                Repository
              </TabsTrigger>
              <TabsTrigger value="history" className="flex items-center gap-2">
                <Clock className="h-4 w-4" />
                History
              </TabsTrigger>
            </TabsList>

            {/* Upload File Tab */}
            <TabsContent value="upload" className="space-y-6">
              <Card className="max-w-2xl mx-auto">
                <CardHeader>
                  <CardTitle className="flex items-center gap-2">
                    <FileText className="h-5 w-5" />
                    Upload Code File
                  </CardTitle>
                </CardHeader>
                <CardContent className="space-y-4">
                  <div className="grid grid-cols-2 gap-4">
                    <div>
                      <label className="block text-sm font-medium mb-2">Filename</label>
                      <Input
                        placeholder="e.g., app.py"
                        value={fileName}
                        onChange={(e) => setFileName(e.target.value)}
                      />
                    </div>
                    <div>
                      <label className="block text-sm font-medium mb-2">Language</label>
                      <select
                        className="w-full p-2 border border-gray-300 rounded-lg"
                        value={language}
                        onChange={(e) => setLanguage(e.target.value)}
                      >
                        <option value="javascript">JavaScript</option>
                        <option value="typescript">TypeScript</option>
                        <option value="python">Python</option>
                        <option value="java">Java</option>
                        <option value="cpp">C++</option>
                        <option value="go">Go</option>
                        <option value="rust">Rust</option>
                      </select>
                    </div>
                  </div>
                  
                  <div>
                    <label className="block text-sm font-medium mb-2">Code Content</label>
                    <Textarea
                      placeholder="Paste your code here..."
                      className="min-h-[200px] font-mono text-sm"
                      value={fileContent}
                      onChange={(e) => setFileContent(e.target.value)}
                    />
                  </div>

                  <Button 
                    onClick={analyzeFile} 
                    disabled={loading}
                    className="w-full bg-gradient-to-r from-blue-600 to-purple-600 hover:from-blue-700 hover:to-purple-700"
                  >
                    {loading ? 'Analyzing...' : 'Analyze Code'}
                  </Button>
                </CardContent>
              </Card>
            </TabsContent>

            {/* Repository Tab */}
            <TabsContent value="repository" className="space-y-6">
              <Card className="max-w-2xl mx-auto">
                <CardHeader>
                  <CardTitle className="flex items-center gap-2">
                    <Github className="h-5 w-5" />
                    Analyze GitHub Repository
                  </CardTitle>
                </CardHeader>
                <CardContent className="space-y-4">
                  <div>
                    <label className="block text-sm font-medium mb-2">Repository URL</label>
                    <Input
                      placeholder="https://github.com/username/repository"
                      value={repoUrl}
                      onChange={(e) => setRepoUrl(e.target.value)}
                    />
                  </div>
                  
                  <div>
                    <label className="block text-sm font-medium mb-2">Branch</label>
                    <Input
                      placeholder="main"
                      value={branch}
                      onChange={(e) => setBranch(e.target.value)}
                    />
                  </div>

                  <Button 
                    onClick={analyzeRepository} 
                    disabled={loading}
                    className="w-full bg-gradient-to-r from-blue-600 to-purple-600 hover:from-blue-700 hover:to-purple-700"
                  >
                    {loading ? 'Analyzing Repository...' : 'Analyze Repository'}
                  </Button>
                </CardContent>
              </Card>
            </TabsContent>

            {/* History Tab */}
            <TabsContent value="history" className="space-y-6">
              <Card>
                <CardHeader>
                  <CardTitle className="flex items-center gap-2">
                    <Clock className="h-5 w-5" />
                    Recent Code Reviews
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  {recentReviews.length > 0 ? (
                    <div className="space-y-4">
                      {recentReviews.map((review, index) => (
                        <div key={index} className="p-4 border rounded-lg hover:bg-gray-50 transition-colors">
                          <div className="flex items-center justify-between mb-2">
                            <div className="flex items-center gap-2">
                              <FileText className="h-4 w-4" />
                              <span className="font-medium">
                                {review.filename || review.repository_url?.split('/').pop()}
                              </span>
                              <Badge variant="outline">{review.language}</Badge>
                            </div>
                            <div className="flex items-center gap-2">
                              <Star className="h-4 w-4" />
                              <span className={`font-bold ${getScoreColor(review.score)}`}>
                                {review.score}/100
                              </span>
                            </div>
                          </div>
                          <div className="flex items-center gap-4 text-sm text-gray-600">
                            <span>{review.issues.length} issues found</span>
                            <span>{review.ai_suggestions.length} AI suggestions</span>
                            <span>{new Date(review.timestamp).toLocaleDateString()}</span>
                          </div>
                        </div>
                      ))}
                    </div>
                  ) : (
                    <p className="text-center text-gray-500 py-8">No reviews yet. Start by analyzing some code!</p>
                  )}
                </CardContent>
              </Card>
            </TabsContent>
          </Tabs>

          {/* Error Display */}
          {error && (
            <Alert className="max-w-2xl mx-auto mb-6" variant="destructive">
              <AlertTriangle className="h-4 w-4" />
              <AlertDescription>{error}</AlertDescription>
            </Alert>
          )}

          {/* Results Display */}
          {results.length > 0 && (
            <div className="space-y-6 mt-8">
              <h2 className="text-2xl font-bold text-center">Analysis Results</h2>
              
              {results.map((result, index) => (
                <Card key={index} className="max-w-6xl mx-auto">
                  <CardHeader>
                    <div className="flex items-center justify-between">
                      <CardTitle className="flex items-center gap-2">
                        <FileText className="h-5 w-5" />
                        {result.filename}
                        <Badge variant="outline">{result.language}</Badge>
                      </CardTitle>
                      <div className="flex items-center gap-2">
                        <Star className="h-5 w-5" />
                        <span className={`text-2xl font-bold ${getScoreColor(result.score)}`}>
                          {result.score}/100
                        </span>
                      </div>
                    </div>
                    <Progress value={result.score} className="w-full" />
                  </CardHeader>
                  
                  <CardContent>
                    <div className="grid md:grid-cols-2 gap-6">
                      {/* Static Analysis Issues */}
                      <div>
                        <h3 className="text-lg font-semibold mb-4 flex items-center gap-2">
                          <Bug className="h-5 w-5" />
                          Static Analysis ({result.issues.length})
                        </h3>
                        
                        {result.issues.length > 0 ? (
                          <div className="space-y-3">
                            {result.issues.map((issue, issueIndex) => (
                              <div key={issueIndex} className="p-3 border rounded-lg">
                                <div className="flex items-start gap-2">
                                  {getSeverityIcon(issue.severity)}
                                  <div className="flex-1">
                                    <div className="flex items-center gap-2 mb-1">
                                      <Badge variant={getSeverityColor(issue.severity)}>
                                        {issue.severity}
                                      </Badge>
                                      <span className="text-sm text-gray-600">
                                        Line {issue.line || 'N/A'}
                                      </span>
                                    </div>
                                    <p className="text-sm font-medium">{issue.message}</p>
                                    {issue.symbol && (
                                      <p className="text-xs text-gray-500 mt-1">
                                        Rule: {issue.symbol}
                                      </p>
                                    )}
                                  </div>
                                </div>
                              </div>
                            ))}
                          </div>
                        ) : (
                          <p className="text-gray-500 text-center py-4">
                            No static analysis issues found! 🎉
                          </p>
                        )}
                      </div>

                      {/* AI Suggestions */}
                      <div>
                        <h3 className="text-lg font-semibold mb-4 flex items-center gap-2">
                          <Lightbulb className="h-5 w-5" />
                          AI Suggestions ({result.ai_suggestions.length})
                        </h3>
                        
                        {result.ai_suggestions.length > 0 ? (
                          <div className="space-y-3">
                            {result.ai_suggestions.map((suggestion, suggestionIndex) => (
                              <div key={suggestionIndex} className="p-3 border rounded-lg">
                                <div className="flex items-start gap-2">
                                  <Lightbulb className="h-4 w-4 mt-0.5 text-yellow-500" />
                                  <div className="flex-1">
                                    <div className="flex items-center gap-2 mb-1">
                                      <Badge variant={getSeverityColor(suggestion.severity)}>
                                        {suggestion.severity}
                                      </Badge>
                                      <Badge variant="outline">{suggestion.category}</Badge>
                                      {suggestion.line_number > 0 && (
                                        <span className="text-sm text-gray-600">
                                          Line {suggestion.line_number}
                                        </span>
                                      )}
                                    </div>
                                    <p className="text-sm font-medium mb-2">{suggestion.title}</p>
                                    <p className="text-sm text-gray-600 mb-2">{suggestion.description}</p>
                                    {suggestion.suggested_fix && (
                                      <div className="bg-green-50 p-2 rounded border">
                                        <p className="text-xs font-medium text-green-800 mb-1">Suggested Fix:</p>
                                        <p className="text-xs text-green-700">{suggestion.suggested_fix}</p>
                                      </div>
                                    )}
                                  </div>
                                </div>
                              </div>
                            ))}
                          </div>
                        ) : (
                          <p className="text-gray-500 text-center py-4">
                            No AI suggestions available.
                          </p>
                        )}
                      </div>
                    </div>
                  </CardContent>
                </Card>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

export default App;