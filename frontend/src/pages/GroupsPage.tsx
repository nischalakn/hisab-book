import React, { useEffect, useState } from 'react';
import {
  Autocomplete,
  Box,
  Button,
  Chip,
  CircularProgress,
  Divider,
  Grid,
  List,
  ListItemButton,
  ListItemText,
  MenuItem,
  Paper,
  Stack,
  TextField,
  Typography,
} from '@mui/material';
import AddIcon from '@mui/icons-material/Add';
import CheckCircleOutlineIcon from '@mui/icons-material/CheckCircleOutline';
import { apiClient, extractErrorMessage, formatCurrency } from '../api/client';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import type { BalanceTransfer, Category, GroupDetail, GroupSummary, UserSearchResult } from '../types/api';

function todayStr(): string {
  return new Date().toISOString().slice(0, 10);
}

export function GroupsPage() {
  const [groups, setGroups] = useState<GroupSummary[]>([]);
  const [selectedGroupId, setSelectedGroupId] = useState<string>('');
  const [detail, setDetail] = useState<GroupDetail | null>(null);
  const [balances, setBalances] = useState<BalanceTransfer[]>([]);
  const [categories, setCategories] = useState<Category[]>([]);
  const [loading, setLoading] = useState(true);
  const [groupsKey, setGroupsKey] = useState(0);
  const [detailKey, setDetailKey] = useState(0);

  const [newGroupName, setNewGroupName] = useState('');
  const [creatingGroup, setCreatingGroup] = useState(false);

  const [searchQuery, setSearchQuery] = useState('');
  const [searchResults, setSearchResults] = useState<UserSearchResult[]>([]);
  const [selectedUser, setSelectedUser] = useState<UserSearchResult | null>(null);
  const [addingMember, setAddingMember] = useState(false);

  const [expDesc, setExpDesc] = useState('');
  const [expAmount, setExpAmount] = useState('');
  const [expDate, setExpDate] = useState(todayStr());
  const [expCategory, setExpCategory] = useState('');
  const [expPaidBy, setExpPaidBy] = useState('');
  const [splitType, setSplitType] = useState<'equal' | 'exact' | 'percentage'>('equal');
  const [customSplits, setCustomSplits] = useState<Record<string, string>>({});
  const [expTags, setExpTags] = useState<string[]>([]);
  const [addingExpense, setAddingExpense] = useState(false);

  const { user } = useAuth();
  const { showToast } = useToast();
  const currency = user?.currency || 'INR';

  useEffect(() => {
    let active = true;
    Promise.all([
      apiClient.get<GroupSummary[]>('/groups'),
      apiClient.get<Category[]>('/categories'),
    ])
      .then(([gRes, cRes]) => {
        if (!active) return;
        setGroups(gRes.data);
        setCategories(cRes.data);
        if (cRes.data.length > 0) {
          setExpCategory((prev) => prev || cRes.data[0].id);
        }
        if (gRes.data.length > 0) {
          setSelectedGroupId((prev) => prev || gRes.data[0].id);
        }
      })
      .catch((err) => {
        if (active) showToast(extractErrorMessage(err, 'Failed to load groups'), 'error');
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [groupsKey, showToast]);

  useEffect(() => {
    if (!selectedGroupId) return;
    let active = true;
    Promise.all([
      apiClient.get<GroupDetail>(`/groups/${selectedGroupId}`),
      apiClient.get<BalanceTransfer[]>(`/groups/${selectedGroupId}/balances`),
    ])
      .then(([dRes, bRes]) => {
        if (!active) return;
        setDetail(dRes.data);
        setBalances(bRes.data);
        if (dRes.data.members.length > 0) {
          setExpPaidBy((prev) => prev || user?.id || dRes.data.members[0].user_id);
          const init: Record<string, string> = {};
          dRes.data.members.forEach((m) => {
            init[m.user_id] = '';
          });
          setCustomSplits(init);
        }
      })
      .catch((err) => {
        if (active) showToast(extractErrorMessage(err, 'Failed to load group details'), 'error');
      });
    return () => {
      active = false;
    };
  }, [selectedGroupId, detailKey, showToast, user?.id]);

  // Live Instagram-style search by username or display name
  useEffect(() => {
    const q = searchQuery.trim();
    if (!q) return;
    let active = true;
    const timer = setTimeout(() => {
      apiClient
        .get<UserSearchResult[]>('/auth/users/search', { params: { q } })
        .then((res) => {
          if (active) setSearchResults(res.data);
        })
        .catch(() => {
          if (active) setSearchResults([]);
        });
    }, 200);
    return () => {
      active = false;
      clearTimeout(timer);
    };
  }, [searchQuery]);

  const loadGroups = () => setGroupsKey((k) => k + 1);
  const loadGroupDetail = () => setDetailKey((k) => k + 1);

  const handleCreateGroup = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newGroupName.trim()) return;
    setCreatingGroup(true);
    try {
      const res = await apiClient.post<GroupSummary>('/groups', { name: newGroupName.trim() });
      setNewGroupName('');
      showToast('Group created', 'success');
      loadGroups();
      setSelectedGroupId(res.data.id);
    } catch (err) {
      showToast(extractErrorMessage(err, 'Could not create group'), 'error');
    } finally {
      setCreatingGroup(false);
    }
  };

  const handleAddMember = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedGroupId || !selectedUser) return;
    setAddingMember(true);
    try {
      await apiClient.post(`/groups/${selectedGroupId}/members`, { user_id: selectedUser.id });
      setSelectedUser(null);
      setSearchQuery('');
      setSearchResults([]);
      showToast(`Added ${selectedUser.display_name}`, 'success');
      loadGroupDetail();
      loadGroups();
    } catch (err) {
      showToast(extractErrorMessage(err, 'Could not add member'), 'error');
    } finally {
      setAddingMember(false);
    }
  };

  const handleAddSharedExpense = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedGroupId || !detail) return;
    setAddingExpense(true);
    try {
      const payload: Record<string, unknown> = {
        paid_by: expPaidBy || user?.id,
        category_id: expCategory || categories[0]?.id,
        amount: expAmount,
        split_type: splitType,
        description: expDesc,
        expense_date: expDate,
        tags: expTags,
      };
      if (splitType === 'exact') {
        payload.splits = detail.members.map((m) => ({
          user_id: m.user_id,
          share_amount: customSplits[m.user_id] || '0',
        }));
      } else if (splitType === 'percentage') {
        payload.splits = detail.members.map((m) => ({
          user_id: m.user_id,
          share_percent: customSplits[m.user_id] || '0',
        }));
      }
      await apiClient.post(`/groups/${selectedGroupId}/expenses`, payload);
      setExpDesc('');
      setExpAmount('');
      setExpTags([]);
      showToast('Shared expense added', 'success');
      loadGroupDetail();
    } catch (err) {
      showToast(extractErrorMessage(err, 'Could not add shared expense'), 'error');
    } finally {
      setAddingExpense(false);
    }
  };

  const handleSettle = async (transfer: BalanceTransfer) => {
    if (!selectedGroupId) return;
    try {
      await apiClient.post(`/groups/${selectedGroupId}/settlements`, {
        from_user: transfer.from_user,
        to_user: transfer.to_user,
        amount: transfer.amount,
        settled_on: todayStr(),
      });
      showToast('Settlement recorded!', 'success');
      loadGroupDetail();
    } catch (err) {
      showToast(extractErrorMessage(err, 'Could not record settlement'), 'error');
    }
  };

  return (
    <Box>
      <Box mb={3}>
        <Typography variant="h5">Shared Expense Groups</Typography>
        <Typography variant="body2" color="text.secondary">
          Search people by name or username, split bills, and settle simplified balances
        </Typography>
      </Box>

      <Grid container spacing={3}>
        <Grid size={{ xs: 12, md: 4 }}>
          <Paper variant="outlined" sx={{ p: 2, mb: 2 }}>
            <Box component="form" onSubmit={handleCreateGroup} sx={{ display: 'flex', gap: 1 }}>
              <TextField
                label="New Group Name"
                size="small"
                value={newGroupName}
                onChange={(e) => setNewGroupName(e.target.value)}
                required
                fullWidth
              />
              <Button
                type="submit"
                size="small"
                variant="contained"
                startIcon={<AddIcon />}
                disabled={creatingGroup}
                sx={{ flexShrink: 0 }}
              >
                {creatingGroup ? '...' : 'Create'}
              </Button>
            </Box>
          </Paper>

          <Paper variant="outlined">
            {loading ? (
              <Box sx={{ display: 'flex', justifyContent: 'center', py: 4 }}>
                <CircularProgress size={24} />
              </Box>
            ) : groups.length === 0 ? (
              <Typography variant="body2" color="text.secondary" p={3}>
                No groups yet. Create one above!
              </Typography>
            ) : (
              <List dense>
                {groups.map((g) => (
                  <ListItemButton
                    key={g.id}
                    selected={g.id === selectedGroupId}
                    onClick={() => setSelectedGroupId(g.id)}
                  >
                    <ListItemText primary={g.name} secondary={`${g.member_count} member(s)`} />
                  </ListItemButton>
                ))}
              </List>
            )}
          </Paper>
        </Grid>

        <Grid size={{ xs: 12, md: 8 }}>
          {!detail ? (
            <Paper variant="outlined" sx={{ p: 5, textAlign: 'center', color: 'text.secondary' }}>
              Select or create a group to manage members, shared expenses, and settlements.
            </Paper>
          ) : (
            <Stack spacing={2.5}>
              <Paper variant="outlined" sx={{ p: 2.5 }}>
                <Typography variant="h6" mb={1.5}>
                  {detail.name} — Members
                </Typography>
                <Stack direction="row" flexWrap="wrap" gap={1} mb={2}>
                  {detail.members.map((m) => (
                    <Chip key={m.user_id} label={`${m.display_name} (@${m.username})`} size="small" variant="outlined" />
                  ))}
                </Stack>
                <Box component="form" onSubmit={handleAddMember} sx={{ display: 'flex', gap: 1, maxWidth: 460 }}>
                  <Autocomplete
                    fullWidth
                    size="small"
                    options={searchResults}
                    value={selectedUser}
                    onChange={(_, val) => setSelectedUser(val)}
                    onInputChange={(_, val) => setSearchQuery(val)}
                    getOptionLabel={(opt) => `${opt.display_name} (@${opt.username})`}
                    isOptionEqualToValue={(a, b) => a.id === b.id}
                    noOptionsText={searchQuery.trim() ? 'No matching users' : 'Type name or username...'}
                    renderInput={(params) => (
                      <TextField {...params} label="Search people by name or @username" />
                    )}
                  />
                  <Button
                    type="submit"
                    size="small"
                    variant="outlined"
                    disabled={addingMember || !selectedUser}
                    sx={{ flexShrink: 0 }}
                  >
                    {addingMember ? '...' : 'Add'}
                  </Button>
                </Box>
              </Paper>

              <Paper variant="outlined" sx={{ p: 2.5 }}>
                <Typography variant="h6" mb={1.5}>
                  Simplified Balances
                </Typography>
                {balances.length === 0 ? (
                  <Stack direction="row" alignItems="center" gap={1} color="success.main">
                    <CheckCircleOutlineIcon fontSize="small" />
                    <Typography variant="body2">All settled up!</Typography>
                  </Stack>
                ) : (
                  <Stack spacing={1.5}>
                    {balances.map((b, idx) => (
                      <Stack
                        key={`${b.from_user}-${b.to_user}-${idx}`}
                        direction="row"
                        justifyContent="space-between"
                        alignItems="center"
                        sx={{ p: 1.5, borderRadius: 2, border: 1, borderColor: 'divider' }}
                      >
                        <Typography variant="body2">
                          <strong>@{b.from_username}</strong> owes <strong>@{b.to_username}</strong>{' '}
                          <strong>{formatCurrency(b.amount, currency)}</strong>
                        </Typography>
                        <Button size="small" variant="contained" color="secondary" onClick={() => handleSettle(b)}>
                          Settle Up
                        </Button>
                      </Stack>
                    ))}
                  </Stack>
                )}
              </Paper>

              <Paper variant="outlined" sx={{ p: 2.5 }}>
                <Typography variant="h6" mb={2}>
                  Add Shared Expense
                </Typography>
                <Box component="form" onSubmit={handleAddSharedExpense} sx={{ display: 'flex', flexDirection: 'column', gap: 2 }}>
                  <Grid container spacing={2}>
                    <Grid size={{ xs: 12, sm: 8 }}>
                      <TextField
                        label="Description"
                        size="small"
                        value={expDesc}
                        onChange={(e) => setExpDesc(e.target.value)}
                        required
                        fullWidth
                      />
                    </Grid>
                    <Grid size={{ xs: 12, sm: 4 }}>
                      <TextField
                        label="Amount"
                        type="number"
                        size="small"
                        inputProps={{ step: '0.01', min: '0.01' }}
                        value={expAmount}
                        onChange={(e) => setExpAmount(e.target.value)}
                        required
                        fullWidth
                      />
                    </Grid>
                    <Grid size={{ xs: 12, sm: 6, md: 3 }}>
                      <TextField
                        select
                        label="Paid By"
                        size="small"
                        value={expPaidBy}
                        onChange={(e) => setExpPaidBy(e.target.value)}
                        fullWidth
                      >
                        {detail.members.map((m) => (
                          <MenuItem key={m.user_id} value={m.user_id}>
                            @{m.username}
                          </MenuItem>
                        ))}
                      </TextField>
                    </Grid>
                    <Grid size={{ xs: 12, sm: 6, md: 3 }}>
                      <TextField
                        select
                        label="Category"
                        size="small"
                        value={expCategory}
                        onChange={(e) => setExpCategory(e.target.value)}
                        fullWidth
                      >
                        {categories.map((c) => (
                          <MenuItem key={c.id} value={c.id}>
                            {c.name}
                          </MenuItem>
                        ))}
                      </TextField>
                    </Grid>
                    <Grid size={{ xs: 12, sm: 6, md: 3 }}>
                      <TextField
                        select
                        label="Split Type"
                        size="small"
                        value={splitType}
                        onChange={(e) => setSplitType(e.target.value as 'equal' | 'exact' | 'percentage')}
                        fullWidth
                      >
                        <MenuItem value="equal">Equal</MenuItem>
                        <MenuItem value="exact">Exact Amounts</MenuItem>
                        <MenuItem value="percentage">Percentages (%)</MenuItem>
                      </TextField>
                    </Grid>
                    <Grid size={{ xs: 12, sm: 6, md: 3 }}>
                      <TextField
                        label="Date"
                        type="date"
                        size="small"
                        value={expDate}
                        onChange={(e) => setExpDate(e.target.value)}
                        InputLabelProps={{ shrink: true }}
                        fullWidth
                      />
                    </Grid>
                    <Grid size={{ xs: 12 }}>
                      <Autocomplete
                        multiple
                        freeSolo
                        options={[]}
                        value={expTags}
                        onChange={(_, val) => setExpTags(val)}
                        renderInput={(params) => (
                          <TextField {...params} label="Tags (press Enter)" size="small" placeholder="trip, dinner..." />
                        )}
                      />
                    </Grid>
                  </Grid>

                  {splitType !== 'equal' && (
                    <Stack direction="row" flexWrap="wrap" gap={1.5}>
                      {detail.members.map((m) => (
                        <TextField
                          key={m.user_id}
                          label={`${m.username} (${splitType === 'exact' ? currency : '%'})`}
                          type="number"
                          size="small"
                          inputProps={{ step: '0.01', min: '0' }}
                          value={customSplits[m.user_id] ?? ''}
                          onChange={(e) =>
                            setCustomSplits((prev) => ({ ...prev, [m.user_id]: e.target.value }))
                          }
                          sx={{ width: 160 }}
                        />
                      ))}
                    </Stack>
                  )}

                  <Button
                    type="submit"
                    size="small"
                    variant="contained"
                    disabled={addingExpense || !expCategory}
                    sx={{ alignSelf: 'flex-start' }}
                  >
                    {addingExpense ? 'Adding...' : 'Add Shared Expense'}
                  </Button>
                </Box>

                <Divider sx={{ my: 2.5 }} />
                <Typography variant="subtitle2" mb={1}>
                  Shared Expenses History
                </Typography>
                {detail.shared_expenses.length === 0 ? (
                  <Typography variant="body2" color="text.secondary">
                    No shared expenses yet.
                  </Typography>
                ) : (
                  <Stack spacing={1}>
                    {detail.shared_expenses.map((se) => (
                      <Stack key={se.id} direction="row" justifyContent="space-between" sx={{ py: 0.75 }}>
                        <Typography variant="body2">
                          <strong>{se.description}</strong> · paid by @{se.paid_by_username} ({se.split_type}) ·{' '}
                          {se.expense_date}
                        </Typography>
                        <Typography variant="body2" fontWeight={700}>
                          {formatCurrency(se.amount, currency)}
                        </Typography>
                      </Stack>
                    ))}
                  </Stack>
                )}
              </Paper>
            </Stack>
          )}
        </Grid>
      </Grid>
    </Box>
  );
}
