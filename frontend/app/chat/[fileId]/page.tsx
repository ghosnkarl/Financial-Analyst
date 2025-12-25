'use client';

import { useState, useEffect } from 'react';
import { useParams, useRouter } from 'next/navigation';
import { Button } from '@/components/ui/button';
import { Textarea } from '@/components/ui/textarea';
import { Card } from '@/components/ui/card';
import { Avatar, AvatarFallback } from '@/components/ui/avatar';
import { Send, Loader2, ArrowLeft } from 'lucide-react';
import { queryData } from '@/lib/api';
import Image from 'next/image';
import ReactMarkdown from 'react-markdown';

interface Message {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  timestamp: Date;
  chartUrl?: string;
  chartType?: string;
  markdownContent?: string;
  chatResponse?: string;
}

export default function ChatPage() {
  const params = useParams();
  const router = useRouter();
  const fileId = params.fileId as string;
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [fileName, setFileName] = useState('');

  useEffect(() => {
    // Decode the fileId to get the actual filename
    const decodedFileName = decodeURIComponent(fileId);
    setFileName(decodedFileName);

    // Add welcome message
    setMessages([
      {
        id: Date.now().toString(),
        role: 'assistant',
        content: `Welcome! I'm ready to help you analyze "${decodedFileName}". Ask me anything about your transaction data!`,
        timestamp: new Date(),
      },
    ]);
  }, [fileId]);

  const handleSend = async () => {
    if (!input.trim() || isLoading) return;

    // Add user message
    const userMessage: Message = {
      id: Date.now().toString(),
      role: 'user',
      content: input.trim(),
      timestamp: new Date(),
    };
    setMessages((prev) => [...prev, userMessage]);
    setInput('');
    setIsLoading(true);

    try {
      const response = await queryData(input.trim(), true, fileName);

      // Fetch markdown content if available
      let markdownContent: string | undefined;
      if (
        response.outputs.markdown &&
        response.outputs.markdown.status === 'success'
      ) {
        const reportPath = response.outputs.markdown.output_path;
        const filename = reportPath.includes('/')
          ? reportPath.split('/').pop()
          : reportPath;
        const reportUrl = `http://localhost:8000/outputs/markdown/${filename}`;

        try {
          const markdownResponse = await fetch(reportUrl);
          if (markdownResponse.ok) {
            markdownContent = await markdownResponse.text();
          }
        } catch (error) {
          console.error('Error fetching markdown:', error);
        }
      }

      // Build assistant response
      let content = '';
      let chartUrl: string | undefined;
      let chartType: string | undefined;
      let chatResponse: string | undefined;

      // Add classification info
      const classification = response.classification;

      // Check if it's a chat response
      if (response.outputs.chat && response.outputs.chat.status === 'success') {
        // For chat responses, use the direct chat response
        chatResponse = response.outputs.chat.response;
        content = chatResponse;
      } else {
        // For chart/markdown responses, build the status message
        content += `📊 Analysis Type: ${classification.output_type}\n\n`;

        // Add chart info if available
        if (
          response.outputs.chart &&
          response.outputs.chart.status === 'success'
        ) {
          const imagePath = response.outputs.chart.image_path;
          const filename = imagePath.includes('/')
            ? imagePath.split('/').pop()
            : imagePath;
          chartUrl = `http://localhost:8000/outputs/chart/${filename}`;
          chartType = response.outputs.chart.chart_type;
          content += `✅ Chart generated: ${response.outputs.chart.chart_type}\n`;
        } else if (response.outputs.chart?.error) {
          content += `❌ Chart error: ${response.outputs.chart.error}\n`;
        }

        // Add report info if available
        if (markdownContent) {
          content += `✅ Report generated\n`;
        } else if (response.outputs.markdown?.error) {
          content += `❌ Report error: ${response.outputs.markdown.error}\n`;
        }

        // Add chat error if applicable
        if (response.outputs.chat?.error) {
          content += `❌ Chat error: ${response.outputs.chat.error}\n`;
        }

        content += `\nStatus: ${response.status}`;
      }

      const assistantMessage: Message = {
        id: (Date.now() + 1).toString(),
        role: 'assistant',
        content,
        timestamp: new Date(),
        chartUrl,
        chartType,
        markdownContent,
        chatResponse,
      };

      setMessages((prev) => [...prev, assistantMessage]);
    } catch (error) {
      const errorMessage: Message = {
        id: (Date.now() + 1).toString(),
        role: 'assistant',
        content: `❌ Error: ${
          error instanceof Error ? error.message : 'Unknown error occurred'
        }`,
        timestamp: new Date(),
      };
      setMessages((prev) => [...prev, errorMessage]);
    } finally {
      setIsLoading(false);
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  return (
    <div className='min-h-screen bg-zinc-50 dark:bg-zinc-950'>
      {/* Header */}
      <header className='border-b bg-white dark:bg-zinc-900 px-6 py-4'>
        <div className='max-w-7xl mx-auto flex items-center gap-4'>
          <Button
            variant='ghost'
            size='icon'
            onClick={() => router.push('/')}
            className='shrink-0'
          >
            <ArrowLeft className='h-5 w-5' />
          </Button>
          <div>
            <h1 className='text-2xl font-bold'>Chat with Transaction Data</h1>
            <p className='text-sm text-zinc-500 dark:text-zinc-400'>
              {fileName}
            </p>
          </div>
        </div>
      </header>

      {/* Main Chat Area */}
      <main className='max-w-5xl mx-auto p-6'>
        <Card className='flex flex-col h-[calc(100vh-200px)] p-0 pt-4 overflow-hidden'>
          {/* Messages Area */}
          <div className='flex-1 overflow-y-auto p-6 space-y-6'>
            {messages.map((message) => (
              <div
                key={message.id}
                className={`flex items-start gap-3 ${
                  message.role === 'user' ? 'flex-row-reverse' : ''
                }`}
              >
                <Avatar className='h-8 w-8 shrink-0'>
                  <AvatarFallback
                    className={
                      message.role === 'user'
                        ? 'bg-blue-500 text-white'
                        : 'bg-zinc-200 dark:bg-zinc-700'
                    }
                  >
                    {message.role === 'user' ? 'U' : 'AI'}
                  </AvatarFallback>
                </Avatar>
                <div
                  className={`flex flex-col max-w-[85%] ${
                    message.role === 'user' ? 'items-end' : 'items-start'
                  }`}
                >
                  <div
                    className={`rounded-lg p-4 ${
                      message.role === 'user'
                        ? 'bg-blue-500 text-white'
                        : 'bg-zinc-100 dark:bg-zinc-800'
                    }`}
                  >
                    <p className='text-sm whitespace-pre-line'>
                      {message.content}
                    </p>
                  </div>

                  {/* Render chart if available */}
                  {message.chartUrl && (
                    <div className='mt-4 rounded-lg border bg-white dark:bg-zinc-900 p-4 w-full'>
                      <h4 className='text-sm font-semibold mb-2'>
                        {message.chartType}
                      </h4>
                      <div className='relative w-full'>
                        <Image
                          src={message.chartUrl}
                          alt={message.chartType || 'Chart'}
                          className='w-full h-auto'
                          width={1200}
                          height={800}
                          unoptimized
                        />
                      </div>
                    </div>
                  )}

                  {/* Render markdown report if available */}
                  {message.markdownContent && (
                    <div className='mt-4 rounded-lg border bg-white dark:bg-zinc-900 p-4 w-full prose prose-sm dark:prose-invert max-w-none'>
                      <ReactMarkdown>{message.markdownContent}</ReactMarkdown>
                    </div>
                  )}

                  <span className='text-xs text-zinc-500 mt-1'>
                    {message.timestamp.toLocaleTimeString()}
                  </span>
                </div>
              </div>
            ))}

            {/* Loading indicator */}
            {isLoading && (
              <div className='flex items-start gap-3'>
                <Avatar className='h-8 w-8'>
                  <AvatarFallback className='bg-zinc-200 dark:bg-zinc-700'>
                    AI
                  </AvatarFallback>
                </Avatar>
                <div className='bg-zinc-100 dark:bg-zinc-800 rounded-lg p-3'>
                  <div className='flex items-center gap-2'>
                    <Loader2 className='h-4 w-4 animate-spin' />
                    <span className='text-sm'>Processing...</span>
                  </div>
                </div>
              </div>
            )}
          </div>

          {/* Input Area */}
          <div className='p-6 border-t bg-zinc-50 dark:bg-zinc-900 relative'>
            <Textarea
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={handleKeyDown}
              placeholder='Ask a question about your transaction data...'
              disabled={isLoading}
              className='resize-none bg-white dark:bg-zinc-800 rounded-2xl'
              rows={4}
            />
            <Button
              onClick={handleSend}
              disabled={!input.trim() || isLoading}
              size='icon'
              className='absolute right-8 bottom-10'
            >
              {isLoading ? (
                <Loader2 className='h-4 w-4 animate-spin' />
              ) : (
                <Send className='h-4 w-4' />
              )}
            </Button>
          </div>
        </Card>
      </main>
    </div>
  );
}
