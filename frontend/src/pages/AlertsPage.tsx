import React, { useEffect, useState } from 'react';
import {
  Box,
  Button,
  CircularProgress,
  IconButton,
  MenuItem,
  Paper,
  Switch,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  TextField,
  Typography,
} from '@mui/material';
import DeleteIcon from '@mui/icons-material/Delete';
import { apiClient, extractErrorMessage } from '../api/client';
import { useToast } from '../context/ToastContext';
import type { AlertRule, Category } from '../types/api';

export function AlertsPage() {
  const [rules, setRules] = useState<AlertRule[]>([]);
  const [categories, setCategories] = useState<Category[]>([]);
  const [categoryId, setCategoryId] = useState('');
  const [threshold, setThreshold] = useState('85');
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);

  const [refreshKey, setRefreshKey] = useState(0);

  const { showToast } = useToast();

  useEffect(() => {
    let active = true;
    Promise.all([
      apiClient.get<AlertRule[]>('/alert-rules'),
      apiClient.get<Category[]>('/categories'),
    ])
      .then(([rRes, cRes]) => {
        if (!active) return;
        setRules(rRes.data);
        setCategories(cRes.data);
      })
      .catch((err) => {
        if (active) showToast(extractErrorMessage(err, 'Failed to load alert rules'), 'error');
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [refreshKey, showToast]);

  const loadData = () => setRefreshKey((k) => k + 1);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    try {
      await apiClient.post('/alert-rules', {
        category_id: categoryId || null,
        threshold_percent: Number(threshold),
        is_active: true,
      });
      showToast('Alert rule added', 'success');
      loadData();
    } catch (err) {
      showToast(extractErrorMessage(err, 'Could not add alert rule'), 'error');
    } finally {
      setSaving(false);
    }
  };

  const handleToggle = async (rule: AlertRule) => {
    try {
      await apiClient.put(`/alert-rules/${rule.id}`, { is_active: !rule.is_active });
      loadData();
    } catch (err) {
      showToast(extractErrorMessage(err, 'Could not update rule'), 'error');
    }
  };

  const handleDelete = async (id: string) => {
    try {
      await apiClient.delete(`/alert-rules/${id}`);
      showToast('Alert rule deleted', 'info');
      loadData();
    } catch (err) {
      showToast(extractErrorMessage(err, 'Could not delete rule'), 'error');
    }
  };

  return (
    <Box>
      <Box mb={3}>
        <Typography variant="h5">Alert Rules</Typography>
        <Typography variant="body2" color="text.secondary">
          Configure custom budget threshold alerts (e.g., 90% triggers when 10% budget remains)
        </Typography>
      </Box>

      <Paper variant="outlined" sx={{ p: 2.5, mb: 3 }}>
        <Box component="form" onSubmit={handleCreate} sx={{ display: 'flex', flexWrap: 'wrap', gap: 2, alignItems: 'center' }}>
          <TextField
            select
            label="Category Scope"
            size="small"
            value={categoryId}
            onChange={(e) => setCategoryId(e.target.value)}
            sx={{ minWidth: 200 }}
          >
            <MenuItem value="">All Categories</MenuItem>
            {categories.map((c) => (
              <MenuItem key={c.id} value={c.id}>
                {c.name}
              </MenuItem>
            ))}
          </TextField>
          <TextField
            label="Threshold (%)"
            type="number"
            size="small"
            inputProps={{ min: 1, max: 200 }}
            value={threshold}
            onChange={(e) => setThreshold(e.target.value)}
            required
          />
          <Button type="submit" size="small" variant="contained" disabled={saving}>
            {saving ? 'Adding...' : 'Add Rule'}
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
            <Table>
              <TableHead>
                <TableRow>
                  <TableCell>Scope</TableCell>
                  <TableCell>Threshold</TableCell>
                  <TableCell>Active</TableCell>
                  <TableCell align="right">Actions</TableCell>
                </TableRow>
              </TableHead>
              <TableBody>
                {rules.map((r) => (
                  <TableRow key={r.id} hover>
                    <TableCell sx={{ fontWeight: 600 }}>{r.category_name || 'All Categories'}</TableCell>
                    <TableCell>{r.threshold_percent}%</TableCell>
                    <TableCell>
                      <Switch checked={r.is_active} onChange={() => handleToggle(r)} />
                    </TableCell>
                    <TableCell align="right">
                      <IconButton size="small" color="error" aria-label="Delete" onClick={() => handleDelete(r.id)}>
                        <DeleteIcon fontSize="small" />
                      </IconButton>
                    </TableCell>
                  </TableRow>
                ))}
                {rules.length === 0 && (
                  <TableRow>
                    <TableCell colSpan={4} align="center" sx={{ py: 5, color: 'text.secondary' }}>
                      No alert rules configured.
                    </TableCell>
                  </TableRow>
                )}
              </TableBody>
            </Table>
          </TableContainer>
        )}
      </Paper>
    </Box>
  );
}
