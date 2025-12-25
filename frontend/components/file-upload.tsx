'use client';

import { useState } from 'react';
import { Button } from '@/components/ui/button';
import { Card } from '@/components/ui/card';
import { Upload, FileSpreadsheet, X } from 'lucide-react';
import { uploadCSV } from '@/lib/api';

interface FileUploadProps {
  onUploadSuccess: (fileInfo: {
    filename: string;
    row_count: number;
    columns: string[];
  }) => void;
  onUploadError: (error: string) => void;
}

export default function FileUpload({ onUploadSuccess, onUploadError }: FileUploadProps) {
  const [isDragging, setIsDragging] = useState(false);
  const [isUploading, setIsUploading] = useState(false);

  const handleFileSelect = async (file: File) => {
    if (!file.name.endsWith('.csv')) {
      onUploadError('Please upload a CSV file');
      return;
    }

    setIsUploading(true);
    try {
      const response = await uploadCSV(file);
      onUploadSuccess({
        filename: response.filename,
        row_count: response.row_count,
        columns: response.columns,
      });
    } catch (error) {
      onUploadError(error instanceof Error ? error.message : 'Upload failed');
    } finally {
      setIsUploading(false);
    }
  };

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    setIsDragging(false);

    const file = e.dataTransfer.files[0];
    if (file) {
      handleFileSelect(file);
    }
  };

  const handleDragOver = (e: React.DragEvent) => {
    e.preventDefault();
    setIsDragging(true);
  };

  const handleDragLeave = () => {
    setIsDragging(false);
  };

  return (
    <Card
      className={`p-8 border-2 border-dashed transition-colors ${
        isDragging
          ? 'border-blue-500 bg-blue-50 dark:bg-blue-950'
          : 'border-zinc-300 dark:border-zinc-700'
      }`}
      onDrop={handleDrop}
      onDragOver={handleDragOver}
      onDragLeave={handleDragLeave}
    >
      <div className='flex flex-col items-center justify-center space-y-4 text-center'>
        <div className='rounded-full bg-blue-100 p-4 dark:bg-blue-900'>
          <FileSpreadsheet className='h-8 w-8 text-blue-600 dark:text-blue-400' />
        </div>

        <div>
          <h3 className='text-lg font-semibold'>Upload CSV File</h3>
          <p className='text-sm text-zinc-500 dark:text-zinc-400'>
            Drag and drop your CSV file here, or click to browse
          </p>
        </div>

        <Button
          onClick={() => {
            const input = document.createElement('input');
            input.type = 'file';
            input.accept = '.csv';
            input.onchange = (e) => {
              const file = (e.target as HTMLInputElement).files?.[0];
              if (file) handleFileSelect(file);
            };
            input.click();
          }}
          disabled={isUploading}
          className='gap-2'
        >
          <Upload className='h-4 w-4' />
          {isUploading ? 'Uploading...' : 'Select File'}
        </Button>
      </div>
    </Card>
  );
}
