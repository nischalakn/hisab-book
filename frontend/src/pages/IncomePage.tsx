import React, { useEffect, useState } from 'react';
import {
  Autocomplete,
  Box,
  Button,
  Chip,
  CircularProgress,
  Dialog,
  DialogActions,
  DialogContent,
  DialogTitle,
  IconButton,
  Paper,
  Stack,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TablePagination,
  TableRow,
  TextField,
  Typography,
} from '@mui/material';
import AddIcon from '@mui/icons-material/Add';
import EditIcon from '@mui/icons-material/Edit';
import DeleteIcon from '@mui/icons-material/Delete';
import { apiClient, extractErrorMessage, formatCurrency } from '../api/client';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import type { Income, IncomePage } from '../types/api';

const INCOME_SOURCES = ['Salary', 'Friend Transfer', 'Freelance', 'Investment', 'Refund', 'Gift', 'Other'];

function todayStr(): string {
  return new Date().toISOString().slice(0, 10);
}

export function IncomePage() {
  const [incomes, setIncomes] = useState<Income[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(0);
  const [pageSize, setPageSize] = useState(10);
  const [filterMonth, setFilterMonth] = useState(todayStr().slice(0, 7));
  const [loading, setLoading] = useState(true);
  const [refreshKey, setRefreshKey] = useState(0);

  const [dialogOpen, setDialogOpen] = useState(false);
  const [editing, setEditing] = useState<Income | null>(null);
  const [formSource, setFormSource] = useState('Salary');
  const [formAmount, setFormAmount] = useState('');
  const [formDate, setFormDate] = useState(todayStr());
  const [formDesc, setFormDesc] = useState('');
  const [formTags, setFormTags] = useState<string[]>([]);
  const [saving, setSaving] = useState(false);

  const { user } = useAuth();
  const { showToast } = useToast();
  const currency = user?.currency || 'INR';

  useEffect(() => {
    let active = true;
    apiClient
      .get<IncomePage>('/incomes', {
        params: {
          month: filterMonth || undefined,
          page: page + 1,
          page_size: pageSize,
        },
      })
      .then((res) => {
        if (!active) return;
        setIncomes(res.data.items);
        setTotal(res.data.total);
      })
      .catch((err) => {
        if (active) showToast(extractErrorMessage(err, 'Failed to load income entries'), 'error');
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [filterMonth, page, pageSize, refreshKey, showToast]);

  const reload = () => setRefreshKey((k) => k + 1);

  const openCreate = () => {
    setEditing(null);
    setFormSource('Salary');
    setFormAmount('');
    setFormDate(todayStr());
    setFormDesc('');
    setFormTags([]);
    setDialogOpen(true);
  };

  const openEdit = (inc: Income) => {
    setEditing(inc);
    setFormSource(inc.source);
    setFormAmount(inc.amount);
    setFormDate(inc.income_date);
    setFormDesc(inc.description);
    setFormTags(inc.tags || []);
    setDialogOpen(true);
  };

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    try {
      const payload = {
        source: formSource,
        amount: formAmount,
        income_date: formDate,
        description: formDesc,
        tags: formTags,
      };
      if (editing) {
        await apiClient.put(`/incomes/${editing.id}`, payload);
        showToast('Income updated', 'success');
      } else {
        await apiClient.post('/incomes', payload);
        showToast('Income recorded!', 'success');
      }
      setDialogOpen(false);
      reload();
    } catch (err) {
      showToast(extractErrorMessage(err, 'Could not save income'), 'error');
    } finally {
      setSaving(false);
    }
  };

  const handleDelete = async (id: string) => {
    try {
      await apiClient.delete(`/incomes/${id}`);
      showToast('Income deleted', 'info');
      reload();
    } catch (err) {
      showToast(extractErrorMessage(err, 'Could not delete income'), 'error');
    }
  };

  return (
    <Box>
      <Stack direction={{ xs: 'column', sm: 'row' }} justifyContent="space-between" alignItems={{ sm: 'center' }} gap={2} mb={3}>
        <Box>
          <Typography variant="h5">Income &amp; Wallet Credits</Typography>
          <Typography variant="body2" color="text.secondary">
            Record salary, friend transfers, freelance, or refunds to fund your wallet &amp; budgets
          </Typography>
        </Box>
        <Button variant="contained" size="small" color="secondary" startIcon={<AddIcon />} onClick={openCreate}>
          Add Income
        </Button>
      </Stack>

      <Paper variant="outlined" sx={{ p: 2, mb: 2.5 }}>
        <Stack direction={{ xs: 'column', sm: 'row' }} gap={2} alignItems="center">
          <TextField
            label="Month"
            type="month"
            size="small"
            value={filterMonth}
            onChange={(e) => {
              setPage(0);
              setFilterMonth(e.target.value);
            }}
            InputLabelProps={{ shrink: true }}
          />
          {filterMonth && (
            <Button
              size="small"
              onClick={() => {
                setFilterMonth('');
                setPage(0);
              }}
            >
              Show All Months
            </Button>
          )}
        </Stack>
      </Paper>

      <Paper variant="outlined">
        {loading ? (
          <Box sx={{ display: 'flex', justifyContent: 'center', py: 6 }}>
            <CircularProgress />
          </Box>
        ) : (
          <>
            <TableContainer>
              <Table size="small">
                <TableHead>
                  <TableRow>
                    <TableCell>Date</TableCell>
                    <TableCell>Source</TableCell>
                    <TableCell>Description</TableCell>
                    <TableCell>Tags</TableCell>
                    <TableCell align="right">Amount</TableCell>
                    <TableCell align="right">Actions</TableCell>
                  </TableRow>
                </TableHead>
                <TableBody>
                  {incomes.length === 0 ? (
                    <TableRow>
                      <TableCell colSpan={6} align="center" sx={{ py: 5, color: 'text.secondary' }}>
                        No income entries recorded yet.
                      </TableCell>
                    </TableRow>
                  ) : (
                    incomes.map((inc) => (
                      <TableRow key={inc.id} hover>
                        <TableCell>{inc.income_date}</TableCell>
                        <TableCell>
                          <Chip label={inc.source} size="small" color="success" variant="outlined" />
                        </TableCell>
                        <TableCell>{inc.description || '—'}</TableCell>
                        <TableCell>
                          <Stack direction="row" gap={0.5} flexWrap="wrap">
                            {(inc.tags || []).map((t) => (
                              <Chip key={t} label={`#${t}`} size="small" variant="outlined" />
                            ))}
                          </Stack>
                        </TableCell>
                        <TableCell align="right" sx={{ fontWeight: 700, color: 'success.main' }}>
                          +{formatCurrency(inc.amount, currency)}
                        </TableCell>
                        <TableCell align="right">
                          <IconButton size="small" aria-label="Edit" onClick={() => openEdit(inc)}>
                            <EditIcon fontSize="small" />
                          </IconButton>
                          <IconButton size="small" aria-label="Delete" color="error" onClick={() => handleDelete(inc.id)}>
                            <DeleteIcon fontSize="small" />
                          </IconButton>
                        </TableCell>
                      </TableRow>
                    ))
                  )}
                </TableBody>
              </Table>
            </TableContainer>
            <TablePagination
              component="div"
              count={total}
              page={page}
              onPageChange={(_, newPage) => setPage(newPage)}
              rowsPerPage={pageSize}
              onRowsPerPageChange={(e) => {
                setPageSize(Number(e.target.value));
                setPage(0);
              }}
            />
          </>
        )}
      </Paper>

      <Dialog open={dialogOpen} onClose={() => setDialogOpen(false)} fullWidth maxWidth="xs">
        <Box component="form" onSubmit={handleSave}>
          <DialogTitle>{editing ? 'Edit Income' : 'Add Income'}</DialogTitle>
          <DialogContent sx={{ display: 'flex', flexDirection: 'column', gap: 2, pt: '16px !important' }}>
            <Autocomplete
              freeSolo
              options={INCOME_SOURCES}
              value={formSource}
              onInputChange={(_, val) => setFormSource(val)}
              renderInput={(params) => <TextField {...params} label="Source (or type custom)" size="small" required />}
            />
            <TextField
              label="Amount"
              type="number"
              size="small"
              inputProps={{ step: '0.01', min: '0.01' }}
              value={formAmount}
              onChange={(e) => setFormAmount(e.target.value)}
              required
              fullWidth
            />
            <TextField
              label="Date"
              type="date"
              size="small"
              value={formDate}
              onChange={(e) => setFormDate(e.target.value)}
              required
              fullWidth
              InputLabelProps={{ shrink: true }}
            />
            <TextField
              label="Description"
              size="small"
              value={formDesc}
              onChange={(e) => setFormDesc(e.target.value)}
              fullWidth
            />
            <Autocomplete
              multiple
              freeSolo
              options={[]}
              value={formTags}
              onChange={(_, val) => setFormTags(val)}
              renderInput={(params) => (
                <TextField {...params} label="Tags (press Enter)" size="small" placeholder="salary, bonus..." />
              )}
            />
          </DialogContent>
          <DialogActions sx={{ px: 3, pb: 2 }}>
            <Button size="small" onClick={() => setDialogOpen(false)} disabled={saving}>
              Cancel
            </Button>
            <Button type="submit" size="small" variant="contained" disabled={saving}>
              {saving ? 'Saving...' : 'Save'}
            </Button>
          </DialogActions>
        </Box>
      </Dialog>
    </Box>
  );
}
