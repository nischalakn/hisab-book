import React, { useEffect, useState } from 'react';
import {
  Alert,
  Box,
  Button,
  CircularProgress,
  IconButton,
  MenuItem,
  Paper,
  Stack,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  TextField,
  Typography,
} from '@mui/material';
import ContentCopyIcon from '@mui/icons-material/ContentCopy';
import DeleteIcon from '@mui/icons-material/Delete';
import { apiClient, extractErrorMessage, formatCurrency } from '../api/client';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import type { Budget, Category, WalletSummary } from '../types/api';

function currentMonthStr(): string {
  const now = new Date();
  return `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, '0')}`;
}

function previousMonthStr(monthStr: string): string {
  const [y, m] = monthStr.split('-').map(Number);
  const d = new Date(y, m - 2, 1);
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}`;
}

export function BudgetsPage() {
  const [month, setMonth] = useState(currentMonthStr());
  const [budgets, setBudgets] = useState<Budget[]>([]);
  const [categories, setCategories] = useState<Category[]>([]);
  const [wallet, setWallet] = useState<WalletSummary | null>(null);
  const [categoryId, setCategoryId] = useState('');
  const [limitAmount, setLimitAmount] = useState('');
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [refreshKey, setRefreshKey] = useState(0);

  const { user } = useAuth();
  const { showToast } = useToast();
  const currency = user?.currency || 'INR';

  useEffect(() => {
    let active = true;
    Promise.all([
      apiClient.get<Budget[]>('/budgets', { params: { month } }),
      apiClient.get<Category[]>('/categories'),
      apiClient.get<WalletSummary>('/reports/wallet-summary', { params: { month } }),
    ])
      .then(([bRes, cRes, wRes]) => {
        if (!active) return;
        setBudgets(bRes.data);
        setCategories(cRes.data);
        setWallet(wRes.data);
        if (cRes.data.length > 0) {
          setCategoryId((prev) => prev || cRes.data[0].id);
        }
      })
      .catch((err) => {
        if (active) showToast(extractErrorMessage(err, 'Failed to load budgets'), 'error');
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [month, refreshKey, showToast]);

  const loadData = () => setRefreshKey((k) => k + 1);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    try {
      await apiClient.post('/budgets', {
        category_id: categoryId,
        month,
        limit_amount: limitAmount,
      });
      setLimitAmount('');
      showToast('Budget saved', 'success');
      loadData();
    } catch (err) {
      showToast(extractErrorMessage(err, 'Could not save budget'), 'error');
    } finally {
      setSaving(false);
    }
  };

  const handleCopyPrevious = async () => {
    const prev = previousMonthStr(month);
    try {
      const res = await apiClient.post<{ copied_count: number; skipped_count: number }>(
        '/budgets/copy',
        null,
        { params: { from: prev, to: month } },
      );
      showToast(`Copied ${res.data.copied_count} budgets from ${prev} (skipped ${res.data.skipped_count})`, 'success');
      loadData();
    } catch (err) {
      showToast(extractErrorMessage(err, 'Failed to copy budgets'), 'error');
    }
  };

  const handleDelete = async (id: string) => {
    try {
      await apiClient.delete(`/budgets/${id}`);
      showToast('Budget removed', 'info');
      loadData();
    } catch (err) {
      showToast(extractErrorMessage(err, 'Failed to delete budget'), 'error');
    }
  };

  const maxPool = Number(wallet?.max_budget_pool || 0);
  const allocated = Number(wallet?.allocated_budget || 0);
  const remainingPool = Math.max(0, maxPool - allocated);

  return (
    <Box>
      <Stack direction={{ xs: 'column', sm: 'row' }} justifyContent="space-between" alignItems={{ sm: 'center' }} gap={2} mb={3}>
        <Box>
          <Typography variant="h5">Monthly Budgets</Typography>
          <Typography variant="body2" color="text.secondary">
            Allocate category budgets up to your available income &amp; wallet balance
          </Typography>
        </Box>
        <Stack direction="row" gap={1.5} alignItems="center">
          <TextField
            label="Month"
            type="month"
            size="small"
            value={month}
            onChange={(e) => setMonth(e.target.value)}
            InputLabelProps={{ shrink: true }}
          />
          <Button variant="outlined" size="small" startIcon={<ContentCopyIcon />} onClick={handleCopyPrevious}>
            Copy Prev Month
          </Button>
        </Stack>
      </Stack>

      <Alert severity={maxPool > 0 ? 'info' : 'warning'} sx={{ mb: 2.5 }}>
        <strong>Available Budget Pool ({month}):</strong> {formatCurrency(maxPool, currency)} ·{' '}
        <strong>Allocated:</strong> {formatCurrency(allocated, currency)} ·{' '}
        <strong>Remaining to Allocate:</strong> {formatCurrency(remainingPool, currency)}
        {maxPool <= 0 && ' — Add income on the Income page before setting budgets.'}
      </Alert>

      <Paper variant="outlined" sx={{ p: 2.5, mb: 3 }}>
        <Box component="form" onSubmit={handleSave} sx={{ display: 'flex', flexWrap: 'wrap', gap: 2, alignItems: 'center' }}>
          <TextField
            select
            label="Category"
            size="small"
            value={categoryId}
            onChange={(e) => setCategoryId(e.target.value)}
            required
            sx={{ minWidth: 200 }}
          >
            {categories.map((c) => (
              <MenuItem key={c.id} value={c.id}>
                {c.name}
              </MenuItem>
            ))}
          </TextField>
          <TextField
            label="Monthly Limit"
            type="number"
            size="small"
            inputProps={{ step: '0.01', min: '1' }}
            value={limitAmount}
            onChange={(e) => setLimitAmount(e.target.value)}
            required
          />
          <Button type="submit" size="small" variant="contained" disabled={saving || !categoryId}>
            {saving ? 'Saving...' : 'Save Budget'}
          </Button>
        </Box>
      </Paper>

      <Paper variant="outlined">
        {loading ? (
          <Box sx={{ display: 'flex', justifyContent: 'center', py: 6 }}>
            <CircularProgress />
          </Box>
        ) : (
          <TableContainer>
            <Table size="small">
              <TableHead>
                <TableRow>
                  <TableCell>Category</TableCell>
                  <TableCell>Month</TableCell>
                  <TableCell align="right">Limit</TableCell>
                  <TableCell align="right">Actions</TableCell>
                </TableRow>
              </TableHead>
              <TableBody>
                {budgets.length === 0 ? (
                  <TableRow>
                    <TableCell colSpan={4} align="center" sx={{ py: 5, color: 'text.secondary' }}>
                      No budgets configured for {month}.
                    </TableCell>
                  </TableRow>
                ) : (
                  budgets.map((b) => (
                    <TableRow key={b.id} hover>
                      <TableCell sx={{ fontWeight: 600 }}>{b.category_name}</TableCell>
                      <TableCell>{b.month.slice(0, 7)}</TableCell>
                      <TableCell align="right" sx={{ fontWeight: 700 }}>
                        {formatCurrency(b.limit_amount, currency)}
                      </TableCell>
                      <TableCell align="right">
                        <IconButton size="small" color="error" aria-label="Delete" onClick={() => handleDelete(b.id)}>
                          <DeleteIcon fontSize="small" />
                        </IconButton>
                      </TableCell>
                    </TableRow>
                  ))
                )}
              </TableBody>
            </Table>
          </TableContainer>
        )}
      </Paper>
    </Box>
  );
}
