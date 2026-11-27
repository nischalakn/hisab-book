import React, { useState } from 'react';
import {
  AppBar,
  Avatar,
  BottomNavigation,
  BottomNavigationAction,
  Box,
  Chip,
  Drawer,
  IconButton,
  List,
  ListItemButton,
  ListItemIcon,
  ListItemText,
  Menu,
  MenuItem,
  Paper,
  Toolbar,
  Tooltip,
  Typography,
  useMediaQuery,
  useTheme,
} from '@mui/material';
import MenuIcon from '@mui/icons-material/Menu';
import DashboardIcon from '@mui/icons-material/Dashboard';
import ReceiptLongIcon from '@mui/icons-material/ReceiptLong';
import TrendingUpIcon from '@mui/icons-material/TrendingUp';
import AccountBalanceWalletIcon from '@mui/icons-material/AccountBalanceWallet';
import NotificationsActiveIcon from '@mui/icons-material/NotificationsActive';
import BarChartIcon from '@mui/icons-material/BarChart';
import SavingsIcon from '@mui/icons-material/Savings';
import GroupsIcon from '@mui/icons-material/Groups';
import DarkModeIcon from '@mui/icons-material/DarkMode';
import LightModeIcon from '@mui/icons-material/LightMode';
import LogoutIcon from '@mui/icons-material/Logout';
import { Link as RouterLink, useLocation, useNavigate } from 'react-router-dom';
import { extractErrorMessage } from '../api/client';
import { useAuth } from '../context/AuthContext';
import { useColorMode } from '../context/ColorModeContext';
import { useToast } from '../context/ToastContext';
import { InstallPwaButton } from './InstallPwaButton';

const DRAWER_WIDTH = 240;
const CURRENCIES = [
  { code: 'INR', label: 'INR (₹)' },
  { code: 'USD', label: 'USD ($)' },
  { code: 'EUR', label: 'EUR (€)' },
  { code: 'GBP', label: 'GBP (£)' },
];

const navItems = [
  { label: 'Dashboard', path: '/', icon: <DashboardIcon /> },
  { label: 'Expenses', path: '/expenses', icon: <ReceiptLongIcon /> },
  { label: 'Income', path: '/income', icon: <TrendingUpIcon /> },
  { label: 'Budgets', path: '/budgets', icon: <AccountBalanceWalletIcon /> },
  { label: 'Groups', path: '/groups', icon: <GroupsIcon /> },
  { label: 'Savings', path: '/savings', icon: <SavingsIcon /> },
  { label: 'Reports', path: '/reports', icon: <BarChartIcon /> },
  { label: 'Alert Rules', path: '/alerts', icon: <NotificationsActiveIcon /> },
];

const mobileBottomItems = [
  navItems[0], // Dashboard
  navItems[1], // Expenses
  navItems[2], // Income
  navItems[3], // Budgets
  navItems[4], // Groups
];

export function AppLayout({ children }: { children: React.ReactNode }) {
  const [mobileOpen, setMobileOpen] = useState(false);
  const [currencyAnchor, setCurrencyAnchor] = useState<null | HTMLElement>(null);

  const { user, changeCurrency, logout } = useAuth();
  const { mode, toggleColorMode } = useColorMode();
  const { showToast } = useToast();
  const location = useLocation();
  const navigate = useNavigate();
  const theme = useTheme();

  const isSmallScreen = useMediaQuery(theme.breakpoints.down('md'));
  const isMobileDevice =
    isSmallScreen || (typeof navigator !== 'undefined' && /Android|iPhone|iPad|Mobile/i.test(navigator.userAgent));

  const handleSelectCurrency = async (code: string) => {
    setCurrencyAnchor(null);
    if (code === user?.currency) return;
    try {
      await changeCurrency(code);
      showToast(`Currency updated to ${code}`, 'success');
    } catch (err) {
      showToast(extractErrorMessage(err, 'Could not change currency'), 'error');
    }
  };

  const drawerContent = (
    <Box sx={{ height: '100%', display: 'flex', flexDirection: 'column', p: 1.5 }}>
      <Box sx={{ px: 1.5, py: 1.5, mb: 1 }}>
        <Typography variant="h6" color="primary" fontWeight={800}>
          Hisab Book
        </Typography>
        <Typography variant="caption" color="text.secondary">
          Expense &amp; Savings Tracker
        </Typography>
      </Box>
      <List sx={{ flexGrow: 1, display: 'flex', flexDirection: 'column', gap: 0.25 }} dense={!isMobileDevice}>
        {navItems.map((item) => {
          const selected = location.pathname === item.path;
          return (
            <ListItemButton
              key={item.path}
              component={RouterLink}
              to={item.path}
              selected={selected}
              onClick={() => setMobileOpen(false)}
              sx={{ borderRadius: 2 }}
            >
              <ListItemIcon sx={{ minWidth: 36 }}>{item.icon}</ListItemIcon>
              <ListItemText primary={item.label} primaryTypographyProps={{ fontWeight: selected ? 700 : 500 }} />
            </ListItemButton>
          );
        })}
      </List>
      <Box sx={{ pt: 1, borderTop: 1, borderColor: 'divider' }}>
        <ListItemButton
          component={RouterLink}
          to="/profile"
          selected={location.pathname === '/profile'}
          onClick={() => setMobileOpen(false)}
          sx={{ borderRadius: 2, px: 1 }}
        >
          <Avatar
            src={user?.avatar_url || undefined}
            sx={{ width: 34, height: 34, mr: 1.5, bgcolor: 'primary.main', fontSize: 14 }}
          >
            {(user?.display_name || user?.username || 'U').slice(0, 2).toUpperCase()}
          </Avatar>
          <Box sx={{ minWidth: 0 }}>
            <Typography variant="body2" fontWeight={700} noWrap>
              {user?.display_name}
            </Typography>
            <Typography variant="caption" color="text.secondary" noWrap display="block">
              @{user?.username} · {user?.currency}
            </Typography>
          </Box>
        </ListItemButton>
      </Box>
    </Box>
  );

  return (
    <Box sx={{ minHeight: '100vh', display: 'flex', bgcolor: 'background.default' }}>
      <AppBar
        position="fixed"
        color="inherit"
        elevation={0}
        sx={{
          borderBottom: 1,
          borderColor: 'divider',
          width: { md: `calc(100% - ${DRAWER_WIDTH}px)` },
          ml: { md: `${DRAWER_WIDTH}px` },
          zIndex: (t) => t.zIndex.drawer + 1,
        }}
      >
        <Toolbar variant={isMobileDevice ? 'regular' : 'dense'} sx={{ justifyContent: 'space-between', gap: 1 }}>
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
            {isSmallScreen && (
              <IconButton edge="start" aria-label="Open navigation" onClick={() => setMobileOpen(true)}>
                <MenuIcon />
              </IconButton>
            )}
            <Typography variant="subtitle1" fontWeight={700}>
              {location.pathname === '/profile'
                ? 'Profile'
                : navItems.find((i) => i.path === location.pathname)?.label || 'Hisab Book'}
            </Typography>
          </Box>
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
            <InstallPwaButton />
            <Tooltip title="Switch currency">
              <Chip
                label={user?.currency || 'INR'}
                size="small"
                color="primary"
                variant="outlined"
                onClick={(e) => setCurrencyAnchor(e.currentTarget)}
                sx={{ cursor: 'pointer', fontWeight: 700 }}
              />
            </Tooltip>
            <Menu
              anchorEl={currencyAnchor}
              open={Boolean(currencyAnchor)}
              onClose={() => setCurrencyAnchor(null)}
            >
              {CURRENCIES.map((c) => (
                <MenuItem
                  key={c.code}
                  selected={c.code === user?.currency}
                  onClick={() => handleSelectCurrency(c.code)}
                >
                  {c.label}
                </MenuItem>
              ))}
            </Menu>
            <Tooltip title={mode === 'dark' ? 'Switch to light mode' : 'Switch to dark mode'}>
              <IconButton aria-label="Toggle theme" onClick={toggleColorMode} size="small">
                {mode === 'dark' ? <LightModeIcon fontSize="small" /> : <DarkModeIcon fontSize="small" />}
              </IconButton>
            </Tooltip>
            <Tooltip title="Profile">
              <IconButton aria-label="Profile" component={RouterLink} to="/profile" size="small">
                <Avatar
                  src={user?.avatar_url || undefined}
                  sx={{ width: 26, height: 26, bgcolor: 'primary.main', fontSize: 12 }}
                >
                  {(user?.display_name || user?.username || 'U').slice(0, 2).toUpperCase()}
                </Avatar>
              </IconButton>
            </Tooltip>
            <Tooltip title="Logout">
              <IconButton aria-label="Logout" onClick={logout} size="small">
                <LogoutIcon fontSize="small" />
              </IconButton>
            </Tooltip>
          </Box>
        </Toolbar>
      </AppBar>

      <Box component="nav" sx={{ width: { md: DRAWER_WIDTH }, flexShrink: { md: 0 } }}>
        <Drawer
          variant={isSmallScreen ? 'temporary' : 'permanent'}
          open={isSmallScreen ? mobileOpen : true}
          onClose={() => setMobileOpen(false)}
          ModalProps={{ keepMounted: true }}
          sx={{
            '& .MuiDrawer-paper': {
              width: DRAWER_WIDTH,
              boxSizing: 'border-box',
              borderRight: 1,
              borderColor: 'divider',
            },
          }}
        >
          {drawerContent}
        </Drawer>
      </Box>

      <Box
        component="main"
        sx={{
          flexGrow: 1,
          width: { xs: '100%', md: `calc(100% - ${DRAWER_WIDTH}px)` },
          minWidth: 0,
          pb: isMobileDevice ? 9 : 4,
        }}
      >
        <Toolbar variant={isMobileDevice ? 'regular' : 'dense'} />
        <Box sx={{ p: { xs: 2, sm: 3 }, maxWidth: 1320, mx: 'auto' }}>{children}</Box>
      </Box>

      {isMobileDevice && isSmallScreen && (
        <Paper
          elevation={3}
          sx={{
            position: 'fixed',
            bottom: 0,
            left: 0,
            right: 0,
            zIndex: (t) => t.zIndex.appBar,
            borderTop: 1,
            borderColor: 'divider',
          }}
        >
          <BottomNavigation
            showLabels
            value={location.pathname}
            onChange={(_, newValue) => navigate(newValue)}
          >
            {mobileBottomItems.map((item) => (
              <BottomNavigationAction
                key={item.path}
                label={item.label}
                value={item.path}
                icon={item.icon}
              />
            ))}
          </BottomNavigation>
        </Paper>
      )}
    </Box>
  );
}
