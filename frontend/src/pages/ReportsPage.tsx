import { useEffect, useState } from 'react';
import {
  Box,
  Button,
  Chip,
  CircularProgress,
  Grid,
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
import DownloadIcon from '@mui/icons-material/Download';
import PictureAsPdfIcon from '@mui/icons-material/PictureAsPdf';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Line,
  ComposedChart,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { apiClient, extractErrorMessage, formatCurrency } from '../api/client';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import type { ComprehensiveReport } from '../types/api';

function currentMonthStr(): string {
  const now = new Date();
  return `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, '0')}`;
}

export function ReportsPage() {
  const [year, setYear] = useState(new Date().getFullYear());
  const [month, setMonth] = useState(currentMonthStr());
  const [startDate, setStartDate] = useState(`${currentMonthStr()}-01`);
  const [endDate, setEndDate] = useState(new Date().toISOString().slice(0, 10));
  const [report, setReport] = useState<ComprehensiveReport | null>(null);
  const [loading, setLoading] = useState(true);
  const [exporting, setExporting] = useState<'csv' | 'pdf' | null>(null);

  const { user } = useAuth();
  const { showToast } = useToast();
  const currency = user?.currency || 'INR';

  useEffect(() => {
    let active = true;
    apiClient
      .get<ComprehensiveReport>('/reports/comprehensive', { params: { year, month } })
      .then((res) => {
        if (active) setReport(res.data);
      })
      .catch((err) => {
        if (active) showToast(extractErrorMessage(err, 'Failed to load comprehensive report'), 'error');
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [year, month, showToast]);

  const handleExport = async (format: 'csv' | 'pdf') => {
    setExporting(format);
    try {
      const res = await apiClient.get('/reports/export', {
        params: { format, start_date: startDate, end_date: endDate },
        responseType: 'blob',
      });
      const blob = new Blob([res.data], {
        type: format === 'csv' ? 'text/csv' : 'application/pdf',
      });
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `hisab-statement-${startDate}-to-${endDate}.${format}`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      window.URL.revokeObjectURL(url);
      showToast(`Exported ${format.toUpperCase()} statement`, 'success');
    } catch (err) {
      showToast(extractErrorMessage(err, 'Could not export statement'), 'error');
    } finally {
      setExporting(null);
    }
  };

  const cashflowData =
    report?.monthly_cashflow.map((m) => ({
      month: m.month.slice(5),
      income: Number(m.income),
      expense: Number(m.expense),
      net: Number(m.net),
    })) || [];

  const bvsData =
    report?.budget_vs_spend.map((b) => ({
      category: b.category_name,
      budget: Number(b.budget),
      spent: Number(b.spent),
    })) || [];

  const pieData =
    report?.category_breakdown.map((c) => ({
      name: c.category_name,
      value: Number(c.total),
      color: c.color,
      percent: c.percent,
    })) || [];

  return (
    <Box>
      <Stack direction={{ xs: 'column', sm: 'row' }} justifyContent="space-between" alignItems={{ sm: 'center' }} gap={2} mb={3}>
        <Box>
          <Typography variant="h5">Comprehensive Reports &amp; E-Statements</Typography>
          <Typography variant="body2" color="text.secondary">
            Cashflow, savings rate, survival runway, category &amp; tag leaks, and bank-style CSV/PDF exports
          </Typography>
        </Box>
        <Stack direction="row" gap={1.5}>
          <TextField
            label="Year"
            type="number"
            size="small"
            value={year}
            onChange={(e) => setYear(Number(e.target.value))}
            sx={{ width: 100 }}
          />
          <TextField
            label="Month"
            type="month"
            size="small"
            value={month}
            onChange={(e) => setMonth(e.target.value)}
            InputLabelProps={{ shrink: true }}
            sx={{ width: 170 }}
          />
        </Stack>
      </Stack>

      <Paper variant="outlined" sx={{ p: 2, mb: 3 }}>
        <Stack direction={{ xs: 'column', md: 'row' }} justifyContent="space-between" alignItems={{ md: 'center' }} gap={2}>
          <Typography variant="subtitle2" fontWeight={700}>
            Export Bank E-Statement
          </Typography>
          <Stack direction="row" flexWrap="wrap" gap={1.5} alignItems="center">
            <TextField
              label="From"
              type="date"
              size="small"
              value={startDate}
              onChange={(e) => setStartDate(e.target.value)}
              InputLabelProps={{ shrink: true }}
            />
            <TextField
              label="To"
              type="date"
              size="small"
              value={endDate}
              onChange={(e) => setEndDate(e.target.value)}
              InputLabelProps={{ shrink: true }}
            />
            <Button
              size="small"
              variant="outlined"
              startIcon={<DownloadIcon />}
              disabled={exporting !== null}
              onClick={() => handleExport('csv')}
            >
              {exporting === 'csv' ? 'Exporting...' : 'Export CSV'}
            </Button>
            <Button
              size="small"
              variant="contained"
              startIcon={<PictureAsPdfIcon />}
              disabled={exporting !== null}
              onClick={() => handleExport('pdf')}
            >
              {exporting === 'pdf' ? 'Generating...' : 'PDF E-Statement'}
            </Button>
          </Stack>
        </Stack>
      </Paper>

      {loading || !report ? (
        <Box sx={{ display: 'flex', justifyContent: 'center', py: 8 }}>
          <CircularProgress />
        </Box>
      ) : (
        <Stack spacing={3}>
          <Grid container spacing={2}>
            <Grid size={{ xs: 12, sm: 6, md: 3 }}>
              <Paper variant="outlined" sx={{ p: 2.5 }}>
                <Typography variant="caption" color="text.secondary" fontWeight={700}>
                  WALLET BALANCE
                </Typography>
                <Typography variant="h5" mt={0.5} color="primary">
                  {formatCurrency(report.wallet.wallet_balance, currency)}
                </Typography>
              </Paper>
            </Grid>
            <Grid size={{ xs: 12, sm: 6, md: 3 }}>
              <Paper variant="outlined" sx={{ p: 2.5 }}>
                <Typography variant="caption" color="text.secondary" fontWeight={700}>
                  SAVINGS RATE ({month})
                </Typography>
                <Typography variant="h5" mt={0.5} color="success.main">
                  {report.wallet.savings_rate_percent}%
                </Typography>
              </Paper>
            </Grid>
            <Grid size={{ xs: 12, sm: 6, md: 3 }}>
              <Paper variant="outlined" sx={{ p: 2.5 }}>
                <Typography variant="caption" color="text.secondary" fontWeight={700}>
                  MONTHLY NET CASHFLOW
                </Typography>
                <Typography
                  variant="h5"
                  mt={0.5}
                  color={Number(report.wallet.monthly_net) >= 0 ? 'success.main' : 'error.main'}
                >
                  {formatCurrency(report.wallet.monthly_net, currency)}
                </Typography>
              </Paper>
            </Grid>
            <Grid size={{ xs: 12, sm: 6, md: 3 }}>
              <Paper variant="outlined" sx={{ p: 2.5 }}>
                <Typography variant="caption" color="text.secondary" fontWeight={700}>
                  FINANCIAL RUNWAY
                </Typography>
                <Typography variant="h5" mt={0.5}>
                  {report.runway_months !== null ? `${report.runway_months} mo` : '—'}
                </Typography>
                <Typography variant="caption" color="text.secondary">
                  Based on avg monthly spend
                </Typography>
              </Paper>
            </Grid>
          </Grid>

          <Grid container spacing={3}>
            <Grid size={{ xs: 12, lg: 7 }}>
              <Paper variant="outlined" sx={{ p: 3 }}>
                <Typography variant="h6" mb={2}>
                  Monthly Cashflow — Income vs Expense vs Net ({year})
                </Typography>
                <Box sx={{ width: '100%', height: 320 }}>
                  <ResponsiveContainer>
                    <ComposedChart data={cashflowData}>
                      <CartesianGrid strokeDasharray="3 3" />
                      <XAxis dataKey="month" />
                      <YAxis />
                      <Tooltip />
                      <Legend />
                      <Bar dataKey="income" name="Income" fill="#10b981" radius={[4, 4, 0, 0]} />
                      <Bar dataKey="expense" name="Expense" fill="#ef4444" radius={[4, 4, 0, 0]} />
                      <Line type="monotone" dataKey="net" name="Net Cashflow" stroke="#1d4ed8" strokeWidth={2.5} />
                    </ComposedChart>
                  </ResponsiveContainer>
                </Box>
              </Paper>
            </Grid>

            <Grid size={{ xs: 12, lg: 5 }}>
              <Paper variant="outlined" sx={{ p: 3 }}>
                <Typography variant="h6" mb={2}>
                  Category Breakdown ({month})
                </Typography>
                {pieData.length === 0 ? (
                  <Typography variant="body2" color="text.secondary" py={8} textAlign="center">
                    No expenses recorded for {month}.
                  </Typography>
                ) : (
                  <Box sx={{ width: '100%', height: 320 }}>
                    <ResponsiveContainer>
                      <PieChart>
                        <Pie data={pieData} dataKey="value" nameKey="name" innerRadius={55} outerRadius={95} label>
                          {pieData.map((entry) => (
                            <Cell key={entry.name} fill={entry.color} />
                          ))}
                        </Pie>
                        <Tooltip />
                        <Legend />
                      </PieChart>
                    </ResponsiveContainer>
                  </Box>
                )}
              </Paper>
            </Grid>

            <Grid size={{ xs: 12, lg: 7 }}>
              <Paper variant="outlined" sx={{ p: 3 }}>
                <Typography variant="h6" mb={2}>
                  Budget vs Spend ({month})
                </Typography>
                {bvsData.length === 0 ? (
                  <Typography variant="body2" color="text.secondary" py={6} textAlign="center">
                    No budgets set for {month}.
                  </Typography>
                ) : (
                  <Box sx={{ width: '100%', height: 300 }}>
                    <ResponsiveContainer>
                      <BarChart data={bvsData}>
                        <CartesianGrid strokeDasharray="3 3" />
                        <XAxis dataKey="category" />
                        <YAxis />
                        <Tooltip />
                        <Legend />
                        <Bar dataKey="budget" name="Budget" fill="#94a3b8" radius={[4, 4, 0, 0]} />
                        <Bar dataKey="spent" name="Spent" fill="#1d4ed8" radius={[4, 4, 0, 0]} />
                      </BarChart>
                    </ResponsiveContainer>
                  </Box>
                )}
              </Paper>
            </Grid>

            <Grid size={{ xs: 12, lg: 5 }}>
              <Paper variant="outlined" sx={{ p: 3 }}>
                <Typography variant="h6" mb={2}>
                  Top Spending Tags ({month})
                </Typography>
                {report.tag_breakdown.length === 0 ? (
                  <Typography variant="body2" color="text.secondary">
                    Add tags to expenses (e.g. #subscriptions, #groceries) to track spending leaks here.
                  </Typography>
                ) : (
                  <TableContainer>
                    <Table size="small">
                      <TableHead>
                        <TableRow>
                          <TableCell>Tag</TableCell>
                          <TableCell align="right">Txns</TableCell>
                          <TableCell align="right">Total</TableCell>
                        </TableRow>
                      </TableHead>
                      <TableBody>
                        {report.tag_breakdown.map((t) => (
                          <TableRow key={t.tag}>
                            <TableCell>
                              <Chip label={`#${t.tag}`} size="small" variant="outlined" />
                            </TableCell>
                            <TableCell align="right">{t.count}</TableCell>
                            <TableCell align="right" sx={{ fontWeight: 700 }}>
                              {formatCurrency(t.total, currency)}
                            </TableCell>
                          </TableRow>
                        ))}
                      </TableBody>
                    </Table>
                  </TableContainer>
                )}
              </Paper>
            </Grid>
          </Grid>
        </Stack>
      )}
    </Box>
  );
}
