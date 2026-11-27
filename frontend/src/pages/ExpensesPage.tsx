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
  MenuItem,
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
import type { Category, Expense, ExpensePage } from '../types/api';

function todayStr(): string {
  return new Date().toISOString().slice(0, 10);
}

export function ExpensesPage() {
  const [expenses, setExpenses] = useState<Expense[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(0);
  const [pageSize, setPageSize] = useState(10);
  const [categories, setCategories] = useState<Category[]>([]);
  const [filterMonth, setFilterMonth] = useState(todayStr().slice(0, 7));
  const [filterCategory, setFilterCategory] = useState('');
  const [loading, setLoading] = useState(true);
  const [refreshKey, setRefreshKey] = useState(0);

  const [dialogOpen, setDialogOpen] = useState(false);
  const [editing, setEditing] = useState<Expense | null>(null);
  const [formCategory, setFormCategory] = useState('');
  const [formAmount, setFormAmount] = useState('');
  const [formDate, setFormDate] = useState(todayStr());
  const [formDesc, setFormDesc] = useState('');
  const [formTags, setFormTags] = useState<string[]>([]);
  const [saving, setSaving] = useState(false);

  const [catDialogOpen, setCatDialogOpen] = useState(false);
  const [newCatName, setNewCatName] = useState('');
  const [newCatColor, setNewCatColor] = useState('#2563eb');
  const [savingCat, setSavingCat] = useState(false);

  const { user } = useAuth();
  const { showToast } = useToast();
  const currency = user?.currency || 'INR';

  useEffect(() => {
    let active = true;
    apiClient
      .get<Category[]>('/categories')
      .then((res) => {
        if (!active) return;
        setCategories(res.data);
        if (res.data.length > 0) {
          setFormCategory((prev) => prev || res.data[0].id);
        }
      })
      .catch((err) => {
        if (active) showToast(extractErrorMessage(err, 'Failed to load categories'), 'error');
      });
    return () => {
      active = false;
    };
  }, [refreshKey, showToast]);

  useEffect(() => {
    let active = true;
    apiClient
      .get<ExpensePage>('/expenses', {
        params: {
          month: filterMonth || undefined,
          category_id: filterCategory || undefined,
          page: page + 1,
          page_size: pageSize,
        },
      })
      .then((res) => {
        if (!active) return;
        setExpenses(res.data.items);
        setTotal(res.data.total);
      })
      .catch((err) => {
        if (active) showToast(extractErrorMessage(err, 'Failed to load expenses'), 'error');
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [filterMonth, filterCategory, page, pageSize, refreshKey, showToast]);

  const reload = () => setRefreshKey((k) => k + 1);

  const openCreate = () => {
    setEditing(null);
    setFormCategory(categories[0]?.id || '');
    setFormAmount('');
    setFormDate(todayStr());
    setFormDesc('');
    setFormTags([]);
    setDialogOpen(true);
  };

  const openEdit = (exp: Expense) => {
    setEditing(exp);
    setFormCategory(exp.category_id);
    setFormAmount(exp.amount);
    setFormDate(exp.expense_date);
    setFormDesc(exp.description);
    setFormTags(exp.tags || []);
    setDialogOpen(true);
  };

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    try {
      const payload = {
        category_id: formCategory,
        amount: formAmount,
        expense_date: formDate,
        description: formDesc,
        tags: formTags,
      };
      if (editing) {
        await apiClient.put(`/expenses/${editing.id}`, payload);
        showToast('Expense updated', 'success');
      } else {
        await apiClient.post('/expenses', payload);
        showToast('Expense added', 'success');
      }
      setDialogOpen(false);
      reload();
    } catch (err) {
      showToast(extractErrorMessage(err, 'Could not save expense'), 'error');
    } finally {
      setSaving(false);
    }
  };

  const handleCreateCategory = async (e: React.FormEvent) => {
    e.preventDefault();
    setSavingCat(true);
    try {
      const res = await apiClient.post<Category>('/categories', {
        name: newCatName.trim(),
        color: newCatColor,
      });
      setCatDialogOpen(false);
      setNewCatName('');
      setFormCategory(res.data.id);
      showToast(`Category "${res.data.name}" created`, 'success');
      reload();
    } catch (err) {
      showToast(extractErrorMessage(err, 'Could not create category'), 'error');
    } finally {
      setSavingCat(false);
    }
  };

  const handleDelete = async (id: string) => {
    try {
      await apiClient.delete(`/expenses/${id}`);
      showToast('Expense deleted', 'info');
      reload();
    } catch (err) {
      showToast(extractErrorMessage(err, 'Could not delete expense'), 'error');
    }
  };

  return (
    <Box>
      <Stack direction={{ xs: 'column', sm: 'row' }} justifyContent="space-between" alignItems={{ sm: 'center' }} gap={2} mb={3}>
        <Box>
          <Typography variant="h5">Expenses</Typography>
          <Typography variant="body2" color="text.secondary">
            Add, filter, tag, and manage your daily expenses and custom categories
          </Typography>
        </Box>
        <Stack direction="row" gap={1}>
          <Button variant="outlined" size="small" onClick={() => setCatDialogOpen(true)}>
            + Custom Category
          </Button>
          <Button variant="contained" size="small" startIcon={<AddIcon />} onClick={openCreate}>
            Add Expense
          </Button>
        </Stack>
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
          <TextField
            select
            label="Category"
            size="small"
            value={filterCategory}
            onChange={(e) => {
              setPage(0);
              setFilterCategory(e.target.value);
            }}
            sx={{ minWidth: 200 }}
          >
            <MenuItem value="">All Categories</MenuItem>
            {categories.map((c) => (
              <MenuItem key={c.id} value={c.id}>
                {c.name}
              </MenuItem>
            ))}
          </TextField>
          {(filterMonth || filterCategory) && (
            <Button
              size="small"
              onClick={() => {
                setFilterMonth('');
                setFilterCategory('');
                setPage(0);
              }}
            >
              Clear Filters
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
                    <TableCell>Category</TableCell>
                    <TableCell>Description</TableCell>
                    <TableCell>Tags</TableCell>
                    <TableCell align="right">Amount</TableCell>
                    <TableCell align="right">Actions</TableCell>
                  </TableRow>
                </TableHead>
                <TableBody>
                  {expenses.length === 0 ? (
                    <TableRow>
                      <TableCell colSpan={6} align="center" sx={{ py: 5, color: 'text.secondary' }}>
                        No expenses match the selected filters.
                      </TableCell>
                    </TableRow>
                  ) : (
                    expenses.map((exp) => (
                      <TableRow key={exp.id} hover>
                        <TableCell>{exp.expense_date}</TableCell>
                        <TableCell>
                          <Chip
                            label={exp.category_name}
                            size="small"
                            sx={{
                              backgroundColor: `${exp.category_color}22`,
                              color: exp.category_color,
                              fontWeight: 700,
                            }}
                          />
                        </TableCell>
                        <TableCell>{exp.description || '—'}</TableCell>
                        <TableCell>
                          <Stack direction="row" gap={0.5} flexWrap="wrap">
                            {(exp.tags || []).map((t) => (
                              <Chip key={t} label={`#${t}`} size="small" variant="outlined" />
                            ))}
                          </Stack>
                        </TableCell>
                        <TableCell align="right" sx={{ fontWeight: 700 }}>
                          {formatCurrency(exp.amount, currency)}
                        </TableCell>
                        <TableCell align="right">
                          <IconButton size="small" aria-label="Edit" onClick={() => openEdit(exp)}>
                            <EditIcon fontSize="small" />
                          </IconButton>
                          <IconButton size="small" aria-label="Delete" color="error" onClick={() => handleDelete(exp.id)}>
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
          <DialogTitle>{editing ? 'Edit Expense' : 'Add Expense'}</DialogTitle>
          <DialogContent sx={{ display: 'flex', flexDirection: 'column', gap: 2, pt: '16px !important' }}>
            <TextField
              select
              label="Category"
              size="small"
              value={formCategory}
              onChange={(e) => setFormCategory(e.target.value)}
              required
              fullWidth
            >
              {categories.map((c) => (
                <MenuItem key={c.id} value={c.id}>
                  {c.name}
                </MenuItem>
              ))}
            </TextField>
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
                <TextField {...params} label="Tags (press Enter)" size="small" placeholder="groceries, coffee..." />
              )}
            />
          </DialogContent>
          <DialogActions sx={{ px: 3, pb: 2 }}>
            <Button size="small" onClick={() => setDialogOpen(false)} disabled={saving}>
              Cancel
            </Button>
            <Button type="submit" size="small" variant="contained" disabled={saving || !formCategory}>
              {saving ? 'Saving...' : 'Save'}
            </Button>
          </DialogActions>
        </Box>
      </Dialog>

      <Dialog open={catDialogOpen} onClose={() => setCatDialogOpen(false)} fullWidth maxWidth="xs">
        <Box component="form" onSubmit={handleCreateCategory}>
          <DialogTitle>New Custom Category</DialogTitle>
          <DialogContent sx={{ display: 'flex', flexDirection: 'column', gap: 2, pt: '16px !important' }}>
            <TextField
              label="Category Name"
              size="small"
              value={newCatName}
              onChange={(e) => setNewCatName(e.target.value)}
              required
              fullWidth
            />
            <TextField
              label="Badge Color"
              type="color"
              size="small"
              value={newCatColor}
              onChange={(e) => setNewCatColor(e.target.value)}
              fullWidth
            />
          </DialogContent>
          <DialogActions sx={{ px: 3, pb: 2 }}>
            <Button size="small" onClick={() => setCatDialogOpen(false)} disabled={savingCat}>
              Cancel
            </Button>
            <Button type="submit" size="small" variant="contained" disabled={savingCat}>
              {savingCat ? 'Creating...' : 'Create'}
            </Button>
          </DialogActions>
        </Box>
      </Dialog>
    </Box>
  );
}
