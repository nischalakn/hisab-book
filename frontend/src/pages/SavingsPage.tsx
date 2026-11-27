import React, { useEffect, useState } from 'react';
import {
  Box,
  Button,
  CircularProgress,
  Dialog,
  DialogActions,
  DialogContent,
  DialogTitle,
  Grid,
  IconButton,
  LinearProgress,
  Paper,
  Stack,
  TextField,
  Typography,
} from '@mui/material';
import AddIcon from '@mui/icons-material/Add';
import DeleteIcon from '@mui/icons-material/Delete';
import { apiClient, extractErrorMessage, formatCurrency } from '../api/client';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import type { SavingsGoal } from '../types/api';

function todayStr(): string {
  return new Date().toISOString().slice(0, 10);
}

export function SavingsPage() {
  const [goals, setGoals] = useState<SavingsGoal[]>([]);
  const [loading, setLoading] = useState(true);
  const [name, setName] = useState('');
  const [targetAmount, setTargetAmount] = useState('');
  const [targetDate, setTargetDate] = useState('');
  const [creating, setCreating] = useState(false);

  const [contribGoal, setContribGoal] = useState<SavingsGoal | null>(null);
  const [contribAmount, setContribAmount] = useState('');
  const [contribDate, setContribDate] = useState(todayStr());
  const [contribNote, setContribNote] = useState('');
  const [addingContrib, setAddingContrib] = useState(false);

  const [refreshKey, setRefreshKey] = useState(0);

  const { user } = useAuth();
  const { showToast } = useToast();
  const currency = user?.currency || 'INR';

  useEffect(() => {
    let active = true;
    apiClient
      .get<SavingsGoal[]>('/savings-goals')
      .then((res) => {
        if (active) setGoals(res.data);
      })
      .catch((err) => {
        if (active) showToast(extractErrorMessage(err, 'Failed to load savings goals'), 'error');
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [refreshKey, showToast]);

  const loadGoals = () => setRefreshKey((k) => k + 1);

  const handleCreateGoal = async (e: React.FormEvent) => {
    e.preventDefault();
    setCreating(true);
    try {
      await apiClient.post('/savings-goals', {
        name,
        target_amount: targetAmount,
        target_date: targetDate || null,
      });
      setName('');
      setTargetAmount('');
      setTargetDate('');
      showToast('Savings goal created', 'success');
      loadGoals();
    } catch (err) {
      showToast(extractErrorMessage(err, 'Could not create savings goal'), 'error');
    } finally {
      setCreating(false);
    }
  };

  const handleDeleteGoal = async (id: string) => {
    try {
      await apiClient.delete(`/savings-goals/${id}`);
      showToast('Goal deleted', 'info');
      loadGoals();
    } catch (err) {
      showToast(extractErrorMessage(err, 'Could not delete goal'), 'error');
    }
  };

  const handleAddContribution = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!contribGoal) return;
    setAddingContrib(true);
    try {
      await apiClient.post(`/savings-goals/${contribGoal.id}/contributions`, {
        amount: contribAmount,
        contributed_on: contribDate,
        note: contribNote,
      });
      setContribGoal(null);
      setContribAmount('');
      setContribNote('');
      showToast('Contribution recorded!', 'success');
      loadGoals();
    } catch (err) {
      showToast(extractErrorMessage(err, 'Could not add contribution'), 'error');
    } finally {
      setAddingContrib(false);
    }
  };

  return (
    <Box>
      <Box mb={3}>
        <Typography variant="h5">Savings Goals</Typography>
        <Typography variant="body2" color="text.secondary">
          Track targets and record deposits toward your financial milestones
        </Typography>
      </Box>

      <Paper variant="outlined" sx={{ p: 2.5, mb: 3 }}>
        <Box component="form" onSubmit={handleCreateGoal} sx={{ display: 'flex', flexWrap: 'wrap', gap: 2, alignItems: 'center' }}>
          <TextField
            label="Goal Name"
            size="small"
            value={name}
            onChange={(e) => setName(e.target.value)}
            required
          />
          <TextField
            label="Target Amount"
            type="number"
            size="small"
            inputProps={{ step: '0.01', min: '1' }}
            value={targetAmount}
            onChange={(e) => setTargetAmount(e.target.value)}
            required
          />
          <TextField
            label="Target Date"
            type="date"
            size="small"
            value={targetDate}
            onChange={(e) => setTargetDate(e.target.value)}
            InputLabelProps={{ shrink: true }}
          />
          <Button type="submit" size="small" variant="contained" startIcon={<AddIcon />} disabled={creating}>
            {creating ? 'Creating...' : 'Create Goal'}
          </Button>
        </Box>
      </Paper>

      {loading ? (
        <Box sx={{ display: 'flex', justifyContent: 'center', py: 6 }}>
          <CircularProgress />
        </Box>
      ) : goals.length === 0 ? (
        <Paper variant="outlined" sx={{ p: 5, textAlign: 'center', color: 'text.secondary' }}>
          No savings goals yet. Create your first goal above.
        </Paper>
      ) : (
        <Grid container spacing={2.5}>
          {goals.map((goal) => (
            <Grid key={goal.id} size={{ xs: 12, md: 6 }}>
              <Paper variant="outlined" sx={{ p: 3 }}>
                <Stack direction="row" justifyContent="space-between" alignItems="flex-start" mb={1}>
                  <Box>
                    <Typography variant="h6">{goal.name}</Typography>
                    {goal.target_date && (
                      <Typography variant="caption" color="text.secondary">
                        Target date: {goal.target_date}
                      </Typography>
                    )}
                  </Box>
                  <IconButton size="small" color="error" aria-label="Delete" onClick={() => handleDeleteGoal(goal.id)}>
                    <DeleteIcon fontSize="small" />
                  </IconButton>
                </Stack>

                <Stack direction="row" justifyContent="space-between" mb={0.75}>
                  <Typography variant="body2" fontWeight={700}>
                    {formatCurrency(goal.total_saved, currency)} saved
                  </Typography>
                  <Typography variant="body2" color="text.secondary">
                    of {formatCurrency(goal.target_amount, currency)} ({goal.progress_percent.toFixed(1)}%)
                  </Typography>
                </Stack>
                <LinearProgress
                  variant="determinate"
                  value={Math.min(100, goal.progress_percent)}
                  color="secondary"
                  sx={{ height: 10, borderRadius: 5, mb: 2 }}
                />

                <Button
                  size="small"
                  variant="outlined"
                  startIcon={<AddIcon />}
                  onClick={() => {
                    setContribGoal(goal);
                    setContribDate(todayStr());
                  }}
                >
                  Add Contribution
                </Button>
              </Paper>
            </Grid>
          ))}
        </Grid>
      )}

      <Dialog open={Boolean(contribGoal)} onClose={() => setContribGoal(null)} fullWidth maxWidth="xs">
        <Box component="form" onSubmit={handleAddContribution}>
          <DialogTitle>Add Contribution — {contribGoal?.name}</DialogTitle>
          <DialogContent sx={{ display: 'flex', flexDirection: 'column', gap: 2, pt: '16px !important' }}>
            <TextField
              label="Amount"
              type="number"
              inputProps={{ step: '0.01', min: '0.01' }}
              value={contribAmount}
              onChange={(e) => setContribAmount(e.target.value)}
              required
              fullWidth
            />
            <TextField
              label="Date"
              type="date"
              value={contribDate}
              onChange={(e) => setContribDate(e.target.value)}
              required
              fullWidth
              InputLabelProps={{ shrink: true }}
            />
            <TextField
              label="Note"
              value={contribNote}
              onChange={(e) => setContribNote(e.target.value)}
              fullWidth
            />
          </DialogContent>
          <DialogActions sx={{ px: 3, pb: 2.5 }}>
            <Button onClick={() => setContribGoal(null)} disabled={addingContrib}>
              Cancel
            </Button>
            <Button type="submit" variant="contained" disabled={addingContrib}>
              {addingContrib ? 'Saving...' : 'Save'}
            </Button>
          </DialogActions>
        </Box>
      </Dialog>
    </Box>
  );
}
