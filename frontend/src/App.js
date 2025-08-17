import React, { useState, useCallback, useRef } from 'react';
import { Upload, Activity, FileImage, AlertTriangle, CheckCircle, Clock, Download, History } from 'lucide-react';
import { Button } from './components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from './components/ui/card';
import { Badge } from './components/ui/badge';
import { Alert, AlertDescription } from './components/ui/alert';
import { Tabs, TabsContent, TabsList, TabsTrigger } from './components/ui/tabs';
import { Progress } from './components/ui/progress';
import './App.css';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;

function App() {
  const [selectedFile, setSelectedFile] = useState(null);
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [analysisResult, setAnalysisResult] = useState(null);
  const [analysisHistory, setAnalysisHistory] = useState([]);
  const [dragActive, setDragActive] = useState(false);
  const [previewUrl, setPreviewUrl] = useState(null);
  const fileInputRef = useRef(null);

  const handleDrag = useCallback((e) => {
    e.preventDefault();
    e.stopPropagation();
    if (e.type === "dragenter" || e.type === "dragover") {
      setDragActive(true);
    } else if (e.type === "dragleave") {
      setDragActive(false);
    }
  }, []);

  const handleDrop = useCallback((e) => {
    e.preventDefault();
    e.stopPropagation();
    setDragActive(false);
    
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      handleFile(e.dataTransfer.files[0]);
    }
  }, []);

  const handleFile = (file) => {
    if (file && file.type.startsWith('image/')) {
      setSelectedFile(file);
      const url = URL.createObjectURL(file);
      setPreviewUrl(url);
      setAnalysisResult(null);
    }
  };

  const handleFileSelect = (e) => {
    if (e.target.files && e.target.files[0]) {
      handleFile(e.target.files[0]);
    }
  };

  const analyzeImage = async () => {
    if (!selectedFile) return;

    setIsAnalyzing(true);
    const formData = new FormData();
    formData.append('file', selectedFile);

    try {
      const response = await fetch(`${BACKEND_URL}/api/analyze-blood-sample`, {
        method: 'POST',
        body: formData,
      });

      if (response.ok) {
        const result = await response.json();
        setAnalysisResult(result);
        fetchAnalysisHistory();
      } else {
        throw new Error('Analysis failed');
      }
    } catch (error) {
      console.error('Error analyzing image:', error);
      setAnalysisResult({
        success: false,
        error: 'Failed to analyze image. Please try again.'
      });
    } finally {
      setIsAnalyzing(false);
    }
  };

  const fetchAnalysisHistory = async () => {
    try {
      const response = await fetch(`${BACKEND_URL}/api/analysis-history`);
      if (response.ok) {
        const data = await response.json();
        setAnalysisHistory(data.analyses || []);
      }
    } catch (error) {
      console.error('Error fetching history:', error);
    }
  };

  const getSeverityColor = (severity) => {
    switch (severity) {
      case 'Severe': return 'destructive';
      case 'Moderate': return 'warning';  
      case 'Mild': return 'secondary';
      default: return 'default';
    }
  };

  const getSeverityIcon = (severity) => {
    switch (severity) {
      case 'Severe': return <AlertTriangle className="h-4 w-4 text-destructive" />;
      case 'Moderate': return <AlertTriangle className="h-4 w-4 text-orange-500" />;
      case 'Mild': return <Clock className="h-4 w-4 text-blue-500" />;
      default: return <CheckCircle className="h-4 w-4 text-green-500" />;
    }
  };

  React.useEffect(() => {
    fetchAnalysisHistory();
  }, []);

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 to-indigo-100">
      <div className="container mx-auto px-4 py-8">
        {/* Header */}
        <div className="text-center mb-8">
          <div className="flex items-center justify-center gap-3 mb-4">
            <Activity className="h-8 w-8 text-blue-600" />
            <h1 className="text-4xl font-bold text-gray-900">BloodVision Lab</h1>
          </div>
          <p className="text-lg text-gray-600 max-w-2xl mx-auto">
            Advanced blood cell blockage detection and analysis using AI-powered microscopy
          </p>
        </div>

        <Tabs defaultValue="analysis" className="w-full">
          <TabsList className="grid w-full grid-cols-2 mb-8">
            <TabsTrigger value="analysis" className="flex items-center gap-2">
              <FileImage className="h-4 w-4" />
              Analysis
            </TabsTrigger>
            <TabsTrigger value="history" className="flex items-center gap-2">
              <History className="h-4 w-4" />
              History
            </TabsTrigger>
          </TabsList>

          <TabsContent value="analysis">
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
              {/* Upload Section */}
              <Card className="h-fit">
                <CardHeader>
                  <CardTitle className="flex items-center gap-2">
                    <Upload className="h-5 w-5" />
                    Upload Blood Sample
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  <div
                    className={`border-2 border-dashed rounded-lg p-8 text-center transition-colors ${
                      dragActive 
                        ? 'border-blue-500 bg-blue-50' 
                        : 'border-gray-300 hover:border-gray-400'
                    }`}
                    onDragEnter={handleDrag}
                    onDragLeave={handleDrag}
                    onDragOver={handleDrag}
                    onDrop={handleDrop}
                  >
                    {previewUrl ? (
                      <div className="space-y-4">
                        <img 
                          src={previewUrl} 
                          alt="Preview" 
                          className="max-w-full max-h-64 mx-auto rounded-lg shadow-md"
                        />
                        <div>
                          <p className="text-sm text-gray-600 mb-2">{selectedFile?.name}</p>
                          <Button 
                            onClick={analyzeImage}
                            disabled={isAnalyzing}
                            className="w-full"
                          >
                            {isAnalyzing ? (
                              <>
                                <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-white mr-2"></div>
                                Analyzing...
                              </>
                            ) : (
                              <>
                                <Activity className="h-4 w-4 mr-2" />
                                Analyze Sample
                              </>
                            )}
                          </Button>
                        </div>
                      </div>
                    ) : (
                      <div className="space-y-4">
                        <FileImage className="h-12 w-12 text-gray-400 mx-auto" />
                        <div>
                          <p className="text-lg font-medium text-gray-900">
                            Drop your blood sample image here
                          </p>
                          <p className="text-sm text-gray-500">
                            or click to browse files
                          </p>
                        </div>
                        <Button 
                          onClick={() => fileInputRef.current?.click()}
                          variant="outline"
                        >
                          Choose File
                        </Button>
                        <input
                          ref={fileInputRef}
                          type="file"
                          accept="image/*"
                          onChange={handleFileSelect}
                          className="hidden"
                        />
                      </div>
                    )}
                  </div>
                </CardContent>
              </Card>

              {/* Results Section */}
              <div className="space-y-6">
                {analysisResult && (
                  <Card>
                    <CardHeader>
                      <CardTitle className="flex items-center gap-2">
                        <Activity className="h-5 w-5" />
                        Analysis Results
                      </CardTitle>
                    </CardHeader>
                    <CardContent>
                      {analysisResult.success ? (
                        <div className="space-y-6">
                          {/* Main Status */}
                          <div className="text-center p-6 rounded-lg bg-gray-50">
                            <div className="flex items-center justify-center gap-3 mb-3">
                              {getSeverityIcon(analysisResult.results.blockage_severity)}
                              <Badge variant={getSeverityColor(analysisResult.results.blockage_severity)}>
                                {analysisResult.results.blockage_detected ? 'Blockage Detected' : 'Normal'}
                              </Badge>
                            </div>
                            <h3 className="text-xl font-semibold mb-2">
                              {analysisResult.results.blockage_severity} Blockage Level
                            </h3>
                            <p className="text-gray-600">
                              {analysisResult.results.affected_cells} of {analysisResult.results.total_cells} cells affected 
                              ({analysisResult.results.blockage_percentage}%)
                            </p>
                          </div>

                          {/* Progress Bar */}
                          <div className="space-y-2">
                            <div className="flex justify-between text-sm">
                              <span>Blockage Percentage</span>
                              <span>{analysisResult.results.blockage_percentage}%</span>
                            </div>
                            <Progress 
                              value={analysisResult.results.blockage_percentage} 
                              className="h-2"
                            />
                          </div>

                          {/* Detailed Stats */}
                          <div className="grid grid-cols-2 gap-4">
                            <div className="bg-blue-50 p-4 rounded-lg">
                              <p className="text-sm text-blue-600 font-medium">Total Cells</p>
                              <p className="text-2xl font-bold text-blue-800">
                                {analysisResult.results.total_cells}
                              </p>
                            </div>
                            <div className="bg-red-50 p-4 rounded-lg">
                              <p className="text-sm text-red-600 font-medium">Affected Cells</p>
                              <p className="text-2xl font-bold text-red-800">
                                {analysisResult.results.affected_cells}
                              </p>
                            </div>
                          </div>

                          {/* Recommendations */}
                          {analysisResult.recommendations && (
                            <div className="space-y-3">
                              <h4 className="font-semibold text-gray-900">Recommendations</h4>
                              {analysisResult.recommendations.map((rec, index) => (
                                <Alert key={index} className={
                                  rec.type === 'urgent' ? 'border-red-200 bg-red-50' :
                                  rec.type === 'warning' ? 'border-orange-200 bg-orange-50' :
                                  rec.type === 'normal' ? 'border-green-200 bg-green-50' :
                                  'border-blue-200 bg-blue-50'
                                }>
                                  <AlertDescription>
                                    <div className="space-y-1">
                                      <p className="font-medium">{rec.message}</p>
                                      <p className="text-sm opacity-80">{rec.action}</p>
                                    </div>
                                  </AlertDescription>
                                </Alert>
                              ))}
                            </div>
                          )}
                        </div>
                      ) : (
                        <Alert variant="destructive">
                          <AlertTriangle className="h-4 w-4" />
                          <AlertDescription>
                            {analysisResult.error || 'Analysis failed. Please try again.'}
                          </AlertDescription>
                        </Alert>
                      )}
                    </CardContent>
                  </Card>
                )}
              </div>
            </div>
          </TabsContent>

          <TabsContent value="history">
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <History className="h-5 w-5" />
                  Analysis History
                </CardTitle>
              </CardHeader>
              <CardContent>
                {analysisHistory.length > 0 ? (
                  <div className="space-y-4">
                    {analysisHistory.map((analysis, index) => (
                      <div key={index} className="flex items-center justify-between p-4 rounded-lg border">
                        <div className="flex items-center gap-4">
                          <div className="flex-shrink-0">
                            {getSeverityIcon(analysis.results.blockage_severity)}
                          </div>
                          <div>
                            <p className="font-medium">{analysis.filename}</p>
                            <p className="text-sm text-gray-500">
                              {new Date(analysis.analysis_timestamp).toLocaleString()}
                            </p>
                          </div>
                        </div>
                        <div className="text-right">
                          <Badge variant={getSeverityColor(analysis.results.blockage_severity)}>
                            {analysis.results.blockage_severity}
                          </Badge>
                          <p className="text-sm text-gray-500 mt-1">
                            {analysis.results.blockage_percentage}% affected
                          </p>
                        </div>
                      </div>
                    ))}
                  </div>
                ) : (
                  <div className="text-center py-8 text-gray-500">
                    <History className="h-12 w-12 mx-auto mb-4 opacity-50" />
                    <p>No analysis history yet</p>
                  </div>
                )}
              </CardContent>
            </Card>
          </TabsContent>
        </Tabs>
      </div>
    </div>
  );
}

export default App;