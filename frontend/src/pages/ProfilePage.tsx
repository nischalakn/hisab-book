import React, { useState } from 'react';
import {
  Avatar,
  Box,
  Button,
  Grid,
  IconButton,
  InputAdornment,
  MenuItem,
  Paper,
  Stack,
  TextField,
  Typography,
} from '@mui/material';
import PhotoCameraIcon from '@mui/icons-material/PhotoCamera';
import Visibility from '@mui/icons-material/Visibility';
import VisibilityOff from '@mui/icons-material/VisibilityOff';
import { apiClient, extractErrorMessage } from '../api/client';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import type { User } from '../types/api';

function resizeImageToDataUrl(file: File): Promise<string> {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => {
      const img = new Image();
      img.onload = () => {
        const size = 128;
        const canvas = document.createElement('canvas');
        canvas.width = size;
        canvas.height = size;
        const ctx = canvas.getContext('2d');
        if (!ctx) return reject(new Error('Canvas unavailable'));
        const minSide = Math.min(img.width, img.height);
        const sx = (img.width - minSide) / 2;
        const sy = (img.height - minSide) / 2;
        ctx.drawImage(img, sx, sy, minSide, minSide, 0, 0, size, size);
        resolve(canvas.toDataURL('image/jpeg', 0.82));
      };
      img.onerror = () => reject(new Error('Invalid image file'));
      img.src = String(reader.result);
    };
    reader.onerror = () => reject(new Error('Failed to read file'));
    reader.readAsDataURL(file);
  });
}

export function ProfilePage() {
  const { user, updateUser } = useAuth();
  const { showToast } = useToast();

  const [username, setUsername] = useState(user?.username || '');
  const [displayName, setDisplayName] = useState(user?.display_name || '');
  const [email, setEmail] = useState(user?.email || '');
  const [currency, setCurrency] = useState(user?.currency || 'INR');
  const [timezone, setTimezone] = useState(user?.timezone || 'Asia/Kolkata');
  const [avatarUrl, setAvatarUrl] = useState<string | null>(user?.avatar_url || null);
  const [savingProfile, setSavingProfile] = useState(false);

  const [currentPassword, setCurrentPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [showPw, setShowPw] = useState(false);
  const [savingPw, setSavingPw] = useState(false);

  const handleAvatarChange = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    try {
      const dataUrl = await resizeImageToDataUrl(file);
      setAvatarUrl(dataUrl);
    } catch (err) {
      showToast(extractErrorMessage(err, 'Could not process image'), 'error');
    }
  };

  const handleSaveProfile = async (e: React.FormEvent) => {
    e.preventDefault();
    setSavingProfile(true);
    try {
      const res = await apiClient.put<User>('/auth/me', {
        username: username.trim(),
        display_name: displayName.trim(),
        email: email.trim() || null,
        currency,
        timezone: timezone.trim(),
        avatar_url: avatarUrl,
      });
      updateUser(res.data);
      showToast('Profile updated!', 'success');
    } catch (err) {
      showToast(extractErrorMessage(err, 'Could not update profile'), 'error');
    } finally {
      setSavingProfile(false);
    }
  };

  const handleChangePassword = async (e: React.FormEvent) => {
    e.preventDefault();
    setSavingPw(true);
    try {
      await apiClient.post('/auth/change-password', {
        current_password: currentPassword,
        new_password: newPassword,
      });
      setCurrentPassword('');
      setNewPassword('');
      showToast('Password changed successfully!', 'success');
    } catch (err) {
      showToast(extractErrorMessage(err, 'Could not change password'), 'error');
    } finally {
      setSavingPw(false);
    }
  };

  return (
    <Box>
      <Box mb={3}>
        <Typography variant="h5">Profile &amp; Account Settings</Typography>
        <Typography variant="body2" color="text.secondary">
          Manage your avatar, username, display details, preferred currency, and password
        </Typography>
      </Box>

      <Grid container spacing={3}>
        <Grid size={{ xs: 12, md: 7 }}>
          <Paper variant="outlined" sx={{ p: 3 }}>
            <Typography variant="h6" mb={2}>
              Account Details
            </Typography>
            <Stack direction="row" alignItems="center" gap={2} mb={2.5}>
              <Avatar
                src={avatarUrl || undefined}
                sx={{ width: 64, height: 64, bgcolor: 'primary.main', fontSize: 22 }}
              >
                {(displayName || username || 'U').slice(0, 2).toUpperCase()}
              </Avatar>
              <Stack direction="row" gap={1}>
                <Button component="label" size="small" variant="outlined" startIcon={<PhotoCameraIcon />}>
                  Upload Photo
                  <input type="file" hidden accept="image/*" onChange={handleAvatarChange} />
                </Button>
                {avatarUrl && (
                  <Button size="small" color="error" onClick={() => setAvatarUrl(null)}>
                    Remove
                  </Button>
                )}
              </Stack>
            </Stack>
            <Box component="form" onSubmit={handleSaveProfile} sx={{ display: 'flex', flexDirection: 'column', gap: 2 }}>
              <TextField
                label="Username"
                size="small"
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                required
                fullWidth
              />
              <TextField
                label="Display Name"
                size="small"
                value={displayName}
                onChange={(e) => setDisplayName(e.target.value)}
                required
                fullWidth
              />
              <TextField
                label="Email"
                type="email"
                size="small"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                fullWidth
              />
              <TextField
                select
                label="Currency"
                size="small"
                value={currency}
                onChange={(e) => setCurrency(e.target.value)}
                fullWidth
              >
                <MenuItem value="INR">INR (₹)</MenuItem>
                <MenuItem value="USD">USD ($)</MenuItem>
                <MenuItem value="EUR">EUR (€)</MenuItem>
                <MenuItem value="GBP">GBP (£)</MenuItem>
              </TextField>
              <TextField
                label="Timezone"
                size="small"
                value={timezone}
                onChange={(e) => setTimezone(e.target.value)}
                fullWidth
              />
              <Button type="submit" variant="contained" size="small" disabled={savingProfile} sx={{ alignSelf: 'flex-start' }}>
                {savingProfile ? 'Saving...' : 'Save Changes'}
              </Button>
            </Box>
          </Paper>
        </Grid>

        <Grid size={{ xs: 12, md: 5 }}>
          <Paper variant="outlined" sx={{ p: 3 }}>
            <Typography variant="h6" mb={2}>
              Change Password
            </Typography>
            <Box component="form" onSubmit={handleChangePassword} sx={{ display: 'flex', flexDirection: 'column', gap: 2 }}>
              <TextField
                label="Current Password"
                type={showPw ? 'text' : 'password'}
                size="small"
                value={currentPassword}
                onChange={(e) => setCurrentPassword(e.target.value)}
                required
                fullWidth
                InputProps={{
                  endAdornment: (
                    <InputAdornment position="end">
                      <IconButton onClick={() => setShowPw((p) => !p)} edge="end" size="small" aria-label="Toggle password">
                        {showPw ? <VisibilityOff fontSize="small" /> : <Visibility fontSize="small" />}
                      </IconButton>
                    </InputAdornment>
                  ),
                }}
              />
              <TextField
                label="New Password"
                type={showPw ? 'text' : 'password'}
                size="small"
                inputProps={{ minLength: 6 }}
                value={newPassword}
                onChange={(e) => setNewPassword(e.target.value)}
                required
                fullWidth
              />
              <Button type="submit" variant="outlined" size="small" disabled={savingPw} sx={{ alignSelf: 'flex-start' }}>
                {savingPw ? 'Updating...' : 'Update Password'}
              </Button>
            </Box>
          </Paper>
        </Grid>
      </Grid>
    </Box>
  );
}
