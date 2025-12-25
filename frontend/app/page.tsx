'use client';

import { useState, useEffect } from 'react';
import FileUpload from '@/components/file-upload';
import FileStats from '@/components/file-stats';
import { TransactionsTable } from '@/components/transactions-table';
import { checkApiHealth, cleanData } from '@/lib/api';
import { Button } from '@/components/ui/button';
import { Sparkles } from 'lucide-react';

interface Message {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  timestamp: Date;
}

interface FileInfo {
  filename: string;
  row_count: number;
  columns: string[];
  is_cleaned?: boolean;
}

export default function Home() {
  const [fileInfo, setFileInfo] = useState<FileInfo | null>(null);
  const [message, setMessage] = useState<Message | null>(null);
  const [isApiOnline, setIsApiOnline] = useState(true);
  const [isCleaningData, setIsCleaningData] = useState(false);

  // Check API health on mount
  useEffect(() => {
    const checkHealth = async () => {
      const online = await checkApiHealth();
      setIsApiOnline(online);
    };
    checkHealth();
  }, []);

  const handleUploadSuccess = (info: FileInfo) => {
    setFileInfo(info);
    setMessage({
      id: Date.now().toString(),
      role: 'assistant',
      content: `File "${
        info.filename
      }" uploaded successfully!\n\n📊 Data loaded:\n- ${info.row_count.toLocaleString()} rows\n- ${
        info.columns.length
      } columns\n\nClick "Clean Data" to prepare it for analysis, then use the Chat button in the table below.`,
      timestamp: new Date(),
    });
  };

  const handleUploadError = (error: string) => {
    setMessage({
      id: Date.now().toString(),
      role: 'assistant',
      content: `❌ Upload failed: ${error}`,
      timestamp: new Date(),
    });
  };

  const handleRemoveFile = () => {
    setFileInfo(null);
    setMessage(null);
  };

  const handleCleanData = async () => {
    if (!fileInfo) return;

    setIsCleaningData(true);
    setMessage({
      id: Date.now().toString(),
      role: 'assistant',
      content: '🧹 Starting data cleaning process...',
      timestamp: new Date(),
    });

    try {
      const response = await cleanData();

      setFileInfo({
        filename: response.filename,
        row_count: response.row_count,
        columns: response.columns,
        is_cleaned: true,
      });

      setMessage({
        id: (Date.now() + 1).toString(),
        role: 'assistant',
        content: `✅ Data cleaned successfully!\n\n📊 Cleaned data:\n- ${response.row_count.toLocaleString()} rows\n- ${
          response.columns.length
        } columns\n\nClick the "Chat" button in the table below to start analyzing your data!`,
        timestamp: new Date(),
      });
    } catch (error) {
      setMessage({
        id: (Date.now() + 1).toString(),
        role: 'assistant',
        content: `❌ Cleaning failed: ${
          error instanceof Error ? error.message : 'Unknown error'
        }`,
        timestamp: new Date(),
      });
    } finally {
      setIsCleaningData(false);
    }
  };

  return (
    <div className='min-h-screen bg-zinc-50 dark:bg-zinc-950'>
      {/* Header */}
      <header className='border-b bg-white dark:bg-zinc-900 px-6 py-4'>
        <div className='max-w-7xl mx-auto'>
          <h1 className='text-2xl font-bold'>Financial Analyst AI</h1>
          <p className='text-sm text-zinc-500 dark:text-zinc-400'>
            Upload CSV data and analyze with AI
          </p>
          {!isApiOnline && (
            <div className='mt-2 text-xs text-red-600 dark:text-red-400'>
              ⚠️ Backend offline - Start the backend server
            </div>
          )}
        </div>
      </header>

      {/* Main Content */}
      <main className='max-w-7xl mx-auto p-6 space-y-6'>
        {/* File Upload/Stats */}
        <div className='grid grid-cols-1 lg:grid-cols-2 gap-6'>
          <div>
            {!fileInfo ? (
              <FileUpload
                onUploadSuccess={handleUploadSuccess}
                onUploadError={handleUploadError}
              />
            ) : (
              <FileStats
                filename={fileInfo.filename}
                rowCount={fileInfo.row_count}
                columns={fileInfo.columns}
                onRemove={handleRemoveFile}
              />
            )}
          </div>

          {/* Status Message & Clean Button */}
          <div className='space-y-4'>
            {message && (
              <div className='rounded-lg border bg-white dark:bg-zinc-900 p-4'>
                <div className='flex items-start gap-3'>
                  <div className='flex-1'>
                    <p className='text-sm whitespace-pre-line'>
                      {message.content}
                    </p>
                    <span className='text-xs text-zinc-500 mt-2 block'>
                      {message.timestamp.toLocaleTimeString()}
                    </span>
                  </div>
                </div>
              </div>
            )}

            {fileInfo && !fileInfo.is_cleaned && (
              <Button
                onClick={handleCleanData}
                disabled={isCleaningData}
                className='w-full gap-2'
                size='lg'
              >
                <Sparkles className='h-5 w-5' />
                {isCleaningData ? 'Cleaning Data...' : 'Clean Data'}
              </Button>
            )}

            {fileInfo?.is_cleaned && (
              <div className='rounded-lg border bg-green-50 dark:bg-green-950 border-green-200 dark:border-green-800 p-4'>
                <p className='text-sm text-green-800 dark:text-green-200 font-medium'>
                  ✓ Data is cleaned and ready for analysis
                </p>
                <p className='text-xs text-green-600 dark:text-green-400 mt-1'>
                  Use the Chat button in the table below to start analyzing
                </p>
              </div>
            )}
          </div>
        </div>

        {/* Transactions Table - Full Width */}
        <TransactionsTable />
      </main>
    </div>
  );
}
