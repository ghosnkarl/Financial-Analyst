'use client';

import { useEffect, useState } from 'react';
import { useRouter } from 'next/navigation';
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { MessageSquare, Trash2 } from 'lucide-react';
import { getTransactionsList, Transaction, deleteFile } from '@/lib/api';

export function TransactionsTable() {
  const router = useRouter();
  const [transactions, setTransactions] = useState<Transaction[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [deletingId, setDeletingId] = useState<string | null>(null);

  useEffect(() => {
    fetchTransactions();
  }, []);

  const fetchTransactions = async () => {
    try {
      setLoading(true);
      setError(null);
      const response = await getTransactionsList();
      setTransactions(response.transactions);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : 'Failed to load transactions'
      );
    } finally {
      setLoading(false);
    }
  };

  const handleDelete = async (fileId: string) => {
    if (!confirm('Are you sure you want to delete this transaction file? This will also delete any cleaned and report files.')) {
      return;
    }

    try {
      setDeletingId(fileId);
      await deleteFile(fileId);
      // Refresh the list after successful deletion
      await fetchTransactions();
    } catch (err) {
      alert(err instanceof Error ? err.message : 'Failed to delete file');
    } finally {
      setDeletingId(null);
    }
  };

  const formatDateTime = (dateString: string | null) => {
    if (!dateString) return '—';
    try {
      return new Date(dateString).toLocaleString();
    } catch {
      return dateString;
    }
  };

  const formatFileName = (fileName: string | null) => {
    if (!fileName) return '—';
    // API now returns original filenames from database, no formatting needed
    return fileName;
  };

  const handleChatClick = (transactionId: string) => {
    // Navigate to chat page with the file ID
    router.push(`/chat/${encodeURIComponent(transactionId)}`);
  };

  if (loading) {
    return (
      <Card>
        <CardHeader>
          <CardTitle>Transaction Files</CardTitle>
        </CardHeader>
        <CardContent>
          <p className='text-sm text-muted-foreground'>
            Loading transactions...
          </p>
        </CardContent>
      </Card>
    );
  }

  if (error) {
    return (
      <Card>
        <CardHeader>
          <CardTitle>Transaction Files</CardTitle>
        </CardHeader>
        <CardContent>
          <p className='text-sm text-destructive'>{error}</p>
        </CardContent>
      </Card>
    );
  }

  if (transactions.length === 0) {
    return (
      <Card>
        <CardHeader>
          <CardTitle>Transaction Files</CardTitle>
        </CardHeader>
        <CardContent>
          <p className='text-sm text-muted-foreground'>
            No transaction files uploaded yet.
          </p>
        </CardContent>
      </Card>
    );
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle>Transaction Files</CardTitle>
      </CardHeader>
      <CardContent>
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Original File</TableHead>
              <TableHead>Uploaded At</TableHead>
              <TableHead>Cleaned File</TableHead>
              <TableHead>Cleaned At</TableHead>
              <TableHead className='text-right'>Actions</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {transactions.map((transaction) => (
              <TableRow key={transaction.id}>
                <TableCell className='font-medium'>
                  {formatFileName(transaction.original_file)}
                </TableCell>
                <TableCell>
                  {formatDateTime(transaction.original_uploaded_at)}
                </TableCell>
                <TableCell>
                  {formatFileName(transaction.cleaned_file)}
                </TableCell>
                <TableCell>{formatDateTime(transaction.cleaned_at)}</TableCell>
                <TableCell className='text-right'>
                  <div className='flex gap-2 justify-end'>
                    <Button
                      onClick={() => handleChatClick(transaction.id)}
                      disabled={!transaction.cleaned_file}
                      size='sm'
                      variant='outline'
                      className='gap-2'
                    >
                      <MessageSquare className='h-4 w-4' />
                      Chat
                    </Button>
                    <Button
                      onClick={() => handleDelete(transaction.id)}
                      disabled={deletingId === transaction.id}
                      size='sm'
                      variant='destructive'
                      className='gap-2'
                    >
                      <Trash2 className='h-4 w-4' />
                      {deletingId === transaction.id ? 'Deleting...' : 'Delete'}
                    </Button>
                  </div>
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </CardContent>
    </Card>
  );
}
