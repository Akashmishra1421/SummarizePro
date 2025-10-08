import React, { useState } from 'react'
import { motion } from 'framer-motion'
import { FileText, Link, Youtube, Upload, Loader2 } from 'lucide-react'
import { Card, CardContent, CardHeader, CardTitle } from '../ui/card'
import { Button } from '../ui/button'
import { Input } from '../ui/input'
import useAppStore from '../../store/useAppStore'
import { summarizeAPI, healthAPI } from '../../api/client'
import toast from 'react-hot-toast'
import TextInput from '../input/TextInput'
import FileInput from '../input/FileInput'
import UrlInput from '../input/UrlInput'
import YoutubeInput from '../input/YoutubeInput'

const InputSection = () => {
  const {
    activeTab,
    setActiveTab,
    isLoading,
    setLoading,
    setSummaryResults,
    setCurrentStep,
    summarySettings,
    hasValidInput,
    getActiveInputContent,
    inputContent
  } = useAppStore()

  const tabs = [
    { id: 'text', label: 'Text', icon: FileText, description: 'Paste or type text directly' },
    { id: 'files', label: 'Files', icon: Upload, description: 'Upload PDF, DOCX, or TXT files' },
    { id: 'url', label: 'URL', icon: Link, description: 'Summarize web articles' },
    { id: 'youtube', label: 'YouTube', icon: Youtube, description: 'Summarize video content' }
  ]

  const testBackendConnection = async () => {
    const result = await healthAPI.testConnection()
    if (result.success) {
      toast.success('Backend connection successful!')
    } else {
      toast.error(`Backend connection failed: ${result.error}`)
    }
  }

  const handleSummarize = async () => {
    if (!hasValidInput()) {
      toast.error('Please provide valid input content')
      return
    }

    setLoading(true)
    setCurrentStep('processing')

    try {
      let result

      switch (activeTab) {
        case 'text':
          result = await summarizeAPI.summarizeText({
            text: inputContent.text,
            max_length: summarySettings.maxLength,
            min_length: summarySettings.minLength,
            summary_type: summarySettings.summaryType
          })
          break

        case 'files':
          result = await summarizeAPI.summarizeDocument(
            inputContent.files,
            {
              maxLength: summarySettings.maxLength,
              minLength: summarySettings.minLength,
              summaryType: summarySettings.summaryType
            }
          )
          break

        case 'url':
          result = await summarizeAPI.summarizeUrl({
            url: inputContent.url,
            max_length: summarySettings.maxLength,
            min_length: summarySettings.minLength,
            summary_type: summarySettings.summaryType
          })
          break

        case 'youtube':
          result = await summarizeAPI.summarizeYoutube({
            url: inputContent.youtubeUrl,
            max_length: summarySettings.maxLength,
            min_length: summarySettings.minLength,
            summary_type: summarySettings.summaryType
          })
          break

        default:
          throw new Error('Invalid content type')
      }

      setSummaryResults(result)
      setCurrentStep('results')
      toast.success('Summary generated successfully!')

    } catch (error) {
      console.error('Summarization error:', error)
      
      // More specific error handling
      if (error.code === 'ECONNABORTED') {
        toast.error('Request timeout. The AI model may be loading or processing large content. Please try again in a few moments.')
      } else if (error.response?.status === 500) {
        toast.error('Server error. The AI model may be loading. Please wait a moment and try again.')
      } else if (error.request && !error.response) {
        toast.error('Cannot connect to the backend server. Please ensure it is running on port 8000.')
      } else {
        toast.error('Failed to generate summary. Please try again.')
      }
      
      setCurrentStep('input')
    } finally {
      setLoading(false)
    }
  }

  const renderInputComponent = () => {
    switch (activeTab) {
      case 'text':
        return <TextInput />
      case 'files':
        return <FileInput />
      case 'url':
        return <UrlInput />
      case 'youtube':
        return <YoutubeInput />
      default:
        return null
    }
  }

  return (
    <Card className="w-full">
      <CardHeader>
        <CardTitle className="flex items-center space-x-2">
          <FileText className="w-5 h-5" />
          <span>Input Content</span>
        </CardTitle>
      </CardHeader>
      <CardContent className="space-y-6">
        {/* Tab Navigation */}
        <div className="grid grid-cols-2 gap-2">
          {tabs.map((tab) => (
            <motion.button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              className={`p-3 rounded-lg border text-left transition-all ${
                activeTab === tab.id
                  ? 'border-primary bg-primary/5 text-primary'
                  : 'border-border hover:border-primary/50'
              }`}
              whileHover={{ scale: 1.02 }}
              whileTap={{ scale: 0.98 }}
            >
              <div className="flex items-center space-x-2 mb-1">
                <tab.icon className="w-4 h-4" />
                <span className="font-medium text-sm">{tab.label}</span>
              </div>
              <p className="text-xs text-muted-foreground">{tab.description}</p>
            </motion.button>
          ))}
        </div>

        {/* Input Component */}
        <div className="min-h-[200px]">
          {renderInputComponent()}
        </div>

        {/* Summary Settings */}
        <div className="space-y-4 p-4 bg-muted/50 rounded-lg">
          <h4 className="font-medium text-sm">Summary Settings</h4>
          
          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="text-xs text-muted-foreground">Max Length</label>
              <Input
                type="number"
                value={summarySettings.maxLength}
                onChange={(e) => useAppStore.getState().updateSummarySettings({
                  maxLength: parseInt(e.target.value) || 150
                })}
                min="50"
                max="500"
                className="h-8"
              />
            </div>
            
            <div>
              <label className="text-xs text-muted-foreground">Min Length</label>
              <Input
                type="number"
                value={summarySettings.minLength}
                onChange={(e) => useAppStore.getState().updateSummarySettings({
                  minLength: parseInt(e.target.value) || 50
                })}
                min="10"
                max="200"
                className="h-8"
              />
            </div>
          </div>

          <div>
            <label className="text-xs text-muted-foreground">Summary Type</label>
            <select
              value={summarySettings.summaryType}
              onChange={(e) => useAppStore.getState().updateSummarySettings({
                summaryType: e.target.value
              })}
              className="w-full h-8 px-2 border border-input rounded-md bg-background text-sm"
            >
              <option value="comprehensive">Comprehensive</option>
              <option value="bullet_points">Bullet Points</option>
              <option value="story">Story Format</option>
            </select>
          </div>
        </div>

        {/* Action Buttons */}
        <div className="space-y-2">
          <Button
            onClick={handleSummarize}
            disabled={!hasValidInput() || isLoading}
            className="w-full"
            size="lg"
          >
            {isLoading ? (
              <>
                <Loader2 className="w-4 h-4 mr-2 animate-spin" />
                Processing...
              </>
            ) : (
              <>
                <FileText className="w-4 h-4 mr-2" />
                Generate Summary
              </>
            )}
          </Button>
          
          <Button
            onClick={testBackendConnection}
            variant="outline"
            className="w-full"
            size="sm"
          >
            Test Backend Connection
          </Button>
        </div>
      </CardContent>
    </Card>
  )
}

export default InputSection
