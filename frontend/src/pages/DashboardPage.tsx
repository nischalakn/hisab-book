import { useEffect, useState } from 'react';
import {
  Alert,
  AlertTitle,
  Box,
  Button,
  Chip,
  CircularProgress,
  Grid,
  LinearProgress,
  Paper,
  Stack,
  TextField,
  Typography,
} from '@mui/material';
import AddIcon from '@mui/icons-material/Add';
import TrendingUpIcon from '@mui/icons-material/TrendingUp';
import { Link as RouterLink } from 'react-router-dom';
import { apiClient, extractErrorMessage, formatCurrency } from '../api/client';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import type { AlertItem, BudgetVsSpendItem, Expense, ExpensePage, SavingsGoal, WalletSummary } from '../types/api';

function currentMonthStr(): string {
  const now = new Date();
  return `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, '0')}`;
}

export function DashboardPage() {
  const [month, setMonth] = useState(currentMonthStr());
  const [loading, setLoading] = useState(true);
  const [alerts, setAlerts] = useState<AlertItem[]>([]);
  const [budgetItems, setBudgetItems] = useState<BudgetVsSpendItem[]>([]);
  const [recentExpenses, setRecentExpenses] = useState<Expense[]>([]);
  const [wallet, setWallet] = useState<WalletSummary | null>(null);
  const [goals, setGoals] = useState<SavingsGoal[]>([]);

  const { user } = useAuth();
  const { showToast } = useToast();
  const currency = user?.currency || 'INR';

  useEffect(() => {
    let active = true;
    Promise.all([
      apiClient.get<AlertItem[]>('/alerts', { params: { month } }),
      apiClient.get<BudgetVsSpendItem[]>('/reports/budget-vs-spend', { params: { month } }),
      apiClient.get<ExpensePage>('/expenses', { params: { month, page: 1, page_size: 5 } }),
      apiClient.get<WalletSummary>('/reports/wallet-summary', { params: { month } }),
      apiClient.get<SavingsGoal[]>('/savings-goals'),
    ])
      .then(([alertsRes, bvsRes, expRes, walletRes, goalsRes]) => {
        if (!active) return;
        setAlerts(alertsRes.data);
        setBudgetItems(bvsRes.data);
        setRecentExpenses(expRes.data.items);
        setWallet(walletRes.data);
        setGoals(goalsRes.data);
      })
      .catch((err) => {
        if (active) showToast(extractErrorMessage(err, 'Failed to load dashboard'), 'error');
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [month, showToast]);

  const totalSaved = goals.reduce((acc, g) => acc + Number(g.total_saved), 0);

  return (
    <Box>
      <Stack direction={{ xs: 'column', sm: 'row' }} justifyContent="space-between" alignItems={{ sm: 'center' }} gap={2} mb={3}>
        <Box>
          <Typography variant="h5">Dashboard</Typography>
          <Typography variant="body2" color="text.secondary">
            Wallet balance, monthly income &amp; expenses, budget health, and alerts
          </Typography>
        </Box>
        <Stack direction="row" gap={1} flexWrap="wrap" alignItems="center">
          <TextField
            label="Month"
            type="month"
            size="small"
            value={month}
            onChange={(e) => setMonth(e.target.value)}
            InputLabelProps={{ shrink: true }}
          />
          <Button
            component={RouterLink}
            to="/income"
            variant="outlined"
            color="secondary"
            size="small"
            startIcon={<TrendingUpIcon />}
          >
            Add Income
          </Button>
          <Button
            component={RouterLink}
            to="/expenses"
            variant="contained"
            size="small"
            startIcon={<AddIcon />}
          >
            Add Expense
          </Button>
        </Stack>
      </Stack>

      {loading ? (
        <Box sx={{ display: 'flex', justifyContent: 'center', py: 8 }}>
          <CircularProgress />
        </Box>
      ) : (
        <Stack spacing={3}>
          {alerts.length > 0 && (
            <Stack spacing={1.5}>
              {alerts.map((alert) => (
                <Alert
                  key={`${alert.category_id}-${alert.threshold_percent}`}
                  severity={alert.severity === 'exceeded' ? 'error' : 'warning'}
                  variant="filled"
                >
                  <AlertTitle>{alert.severity === 'exceeded' ? 'Budget Exceeded' : 'Budget Warning'}</AlertTitle>
                  {alert.message} — Spent {formatCurrency(alert.spent, currency)} of{' '}
                  {formatCurrency(alert.budget, currency)}
                </Alert>
              ))}
            </Stack>
          )}

          <Grid container spacing={2}>
            <Grid size={{ xs: 12, sm: 6, md: 3 }}>
              <Paper variant="outlined" sx={{ p: 2.5 }}>
                <Typography variant="caption" color="text.secondary" fontWeight={700}>
                  WALLET BALANCE
                </Typography>
                <Typography
                  variant="h5"
                  mt={0.5}
                  color={Number(wallet?.wallet_balance || 0) >= 0 ? 'primary.main' : 'error.main'}
                >
                  {formatCurrency(wallet?.wallet_balance || 0, currency)}
                </Typography>
                <Typography variant="caption" color="text.secondary">
                  All-time Income − Expenses
                </Typography>
              </Paper>
            </Grid>
            <Grid size={{ xs: 12, sm: 6, md: 3 }}>
              <Paper variant="outlined" sx={{ p: 2.5 }}>
                <Typography variant="caption" color="text.secondary" fontWeight={700}>
                  INCOME ({month})
                </Typography>
                <Typography variant="h5" mt={0.5} color="success.main">
                  +{formatCurrency(wallet?.monthly_income || 0, currency)}
                </Typography>
                <Typography variant="caption" color="text.secondary">
                  Savings rate: {wallet?.savings_rate_percent ?? 0}%
                </Typography>
              </Paper>
            </Grid>
            <Grid size={{ xs: 12, sm: 6, md: 3 }}>
              <Paper variant="outlined" sx={{ p: 2.5 }}>
                <Typography variant="caption" color="text.secondary" fontWeight={700}>
                  EXPENSES ({month})
                </Typography>
                <Typography variant="h5" mt={0.5} color="error.main">
                  -{formatCurrency(wallet?.monthly_expenses || 0, currency)}
                </Typography>
                <Typography variant="caption" color="text.secondary">
                  Active alerts: {alerts.length}
                </Typography>
              </Paper>
            </Grid>
            <Grid size={{ xs: 12, sm: 6, md: 3 }}>
              <Paper variant="outlined" sx={{ p: 2.5 }}>
                <Typography variant="caption" color="text.secondary" fontWeight={700}>
                  SAVINGS GOALS
                </Typography>
                <Typography variant="h5" mt={0.5} color="secondary.main">
                  {formatCurrency(totalSaved, currency)}
                </Typography>
                <Typography variant="caption" color="text.secondary">
                  Across {goals.length} goal(s)
                </Typography>
              </Paper>
            </Grid>
          </Grid>

          <Grid container spacing={2.5}>
            <Grid size={{ xs: 12, lg: 7 }}>
              <Paper variant="outlined" sx={{ p: 3 }}>
                <Typography variant="h6" mb={2}>
                  Budget vs Spend ({month})
                </Typography>
                {budgetItems.length === 0 ? (
                  <Typography variant="body2" color="text.secondary">
                    No budgets set for {month}. Add income first, then configure budgets.
                  </Typography>
                ) : (
                  <Stack spacing={2.5}>
                    {budgetItems.map((item) => {
                      const barColor =
                        item.status === 'exceeded'
                          ? 'error'
                          : item.status === 'warning'
                            ? 'warning'
                            : 'success';
                      return (
                        <Box key={item.category_id}>
                          <Stack direction="row" justifyContent="space-between" alignItems="center" mb={0.75} flexWrap="wrap" gap={1}>
                            <Stack direction="row" alignItems="center" gap={1}>
                              <Box
                                sx={{
                                  width: 10,
                                  height: 10,
                                  borderRadius: '50%',
                                  backgroundColor: item.category_color,
                                }}
                              />
                              <Typography variant="body2" fontWeight={700}>
                                {item.category_name}
                              </Typography>
                              <Chip label={item.status.toUpperCase()} size="small" color={barColor} variant="outlined" />
                            </Stack>
                            <Typography variant="body2" color="text.secondary">
                              {formatCurrency(item.spent, currency)} / {formatCurrency(item.budget, currency)} (
                              {item.percent_used.toFixed(0)}%)
                            </Typography>
                          </Stack>
                          <LinearProgress
                            variant="determinate"
                            value={Math.min(100, item.percent_used)}
                            color={barColor}
                            sx={{ height: 8, borderRadius: 4 }}
                          />
                        </Box>
                      );
                    })}
                  </Stack>
                )}
              </Paper>
            </Grid>

            <Grid size={{ xs: 12, lg: 5 }}>
              <Paper variant="outlined" sx={{ p: 3 }}>
                <Typography variant="h6" mb={2}>
                  Recent Expenses ({month})
                </Typography>
                {recentExpenses.length === 0 ? (
                  <Typography variant="body2" color="text.secondary">
                    No expenses recorded for {month}.
                  </Typography>
                ) : (
                  <Stack spacing={1.5}>
                    {recentExpenses.map((exp) => (
                      <Stack
                        key={exp.id}
                        direction="row"
                        justifyContent="space-between"
                        alignItems="center"
                        sx={{ py: 1, borderBottom: 1, borderColor: 'divider' }}
                      >
                        <Box>
                          <Typography variant="body2" fontWeight={600}>
                            {exp.description || exp.category_name}
                          </Typography>
                          <Typography variant="caption" color="text.secondary">
                            {exp.category_name} · {exp.expense_date}
                          </Typography>
                        </Box>
                        <Typography variant="body2" fontWeight={700}>
                          {formatCurrency(exp.amount, currency)}
                        </Typography>
                      </Stack>
                    ))}
                  </Stack>
                )}
              </Paper>
            </Grid>
          </Grid>
        </Stack>
      )}
    </Box>
  );
}
