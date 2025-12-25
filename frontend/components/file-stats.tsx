'use client';

import { Card } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { FileSpreadsheet, X, BarChart3, Table2 } from 'lucide-react';

interface FileStatsProps {
  filename: string;
  rowCount: number;
  columns: string[];
  onRemove: () => void;
}

export default function FileStats({
  filename,
  rowCount,
  columns,
  onRemove,
}: FileStatsProps) {
  const splitColumns = columns[0].split(';').map((col) => col.trim());
  return (
    <Card className='p-6'>
      <div className='flex items-start justify-between mb-4'>
        <div className='flex items-center gap-3'>
          <div className='rounded-lg bg-green-100 p-3 dark:bg-green-900'>
            <FileSpreadsheet className='h-5 w-5 text-green-600 dark:text-green-400' />
          </div>
          <div>
            <h3 className='font-semibold'>{filename}</h3>
            <p className='text-sm text-zinc-500 dark:text-zinc-400'>
              CSV Data File
            </p>
          </div>
        </div>
        <Button
          variant='ghost'
          size='icon'
          onClick={onRemove}
          className='h-8 w-8'
        >
          <X className='h-4 w-4' />
        </Button>
      </div>

      <div className='space-y-3'>
        <div className='flex items-center gap-2 text-sm'>
          <Table2 className='h-4 w-4 text-zinc-500' />
          <span className='font-medium'>Rows:</span>
          <span className='text-zinc-600 dark:text-zinc-400'>
            {rowCount.toLocaleString()}
          </span>
        </div>

        <div className='flex items-start gap-2 text-sm'>
          <BarChart3 className='h-4 w-4 text-zinc-500 mt-0.5' />
          <div className='flex-1'>
            <span className='font-medium'>
              Columns ({splitColumns.length}):
            </span>
            <div className='mt-1 flex flex-wrap gap-1'>
              {splitColumns.map((col, idx) => (
                <span
                  key={idx}
                  className='inline-block rounded-md bg-zinc-100 px-2 py-1 text-xs dark:bg-zinc-800'
                >
                  {col}
                </span>
              ))}
            </div>
          </div>
        </div>
      </div>
    </Card>
  );
}
