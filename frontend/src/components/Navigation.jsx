import React from 'react'
import { useNavigate, useLocation } from 'react-router-dom'
import {
  AppBar,
  Toolbar,
  Typography,
  Button,
  Box,
  IconButton,
  Tooltip,
  Container,
  Divider,
} from '@mui/material'
import LanguageIcon from '@mui/icons-material/Language'
import { useAuth } from '../contexts/AuthContext'
import { useLanguage } from '../contexts/LanguageContext'

const Navigation = () => {
  const navigate = useNavigate()
  const location = useLocation()
  const { logout } = useAuth()
  const { toggleLanguage, t } = useLanguage()

  const navItems = [
    { path: '/dashboard', label: t('navigation.dashboard') },
    { path: '/jobs', label: t('navigation.jobs') },
    { path: '/applications', label: t('navigation.applications') },
    { path: '/resume', label: t('navigation.resume') },
    { path: '/resume-analysis', label: t('navigation.resumeAnalysis') },
    { path: '/keywords', label: t('navigation.keywords') },
    { path: '/search-history', label: t('navigation.searchHistory') },
    { path: '/automation', label: t('navigation.automation') },
    { path: '/chat', label: t('navigation.chat') },
    { path: '/guide', label: t('navigation.guide') },
  ]

  return (
    <AppBar
      position="fixed"
      elevation={2}
      sx={{
        zIndex: (theme) => theme.zIndex.drawer + 1,
        background: 'rgba(12, 31, 48, 0.92)',
        backdropFilter: 'blur(16px)',
        borderBottom: '1px solid rgba(148, 163, 255, 0.15)',
      }}
    >
      <Container maxWidth="lg" disableGutters>
        <Toolbar
          disableGutters
          sx={{
            minHeight: { xs: 64, sm: 72 },
            px: { xs: 2, sm: 3 },
            display: 'flex',
            alignItems: 'center',
            gap: 2,
          }}
        >
          <Typography
            variant="h6"
            component="button"
            onClick={() => navigate('/dashboard')}
            style={{ all: 'unset' }}
            sx={{
              fontWeight: 700,
              fontSize: { xs: '1rem', sm: '1.15rem' },
              letterSpacing: 0.5,
              cursor: 'pointer',
              color: '#f8fafc',
              background: 'linear-gradient(135deg, #74b9ff 0%, #a29bfe 100%)',
              WebkitBackgroundClip: 'text',
              WebkitTextFillColor: 'transparent',
            }}
          >
            {t('navigation.brand')}
          </Typography>
          <Divider
            orientation="vertical"
            flexItem
            sx={{ borderColor: 'rgba(255,255,255,0.1)', mx: 2, display: { xs: 'none', md: 'block' } }}
          />
          <Box
            sx={{
              flexGrow: 1,
              display: 'flex',
              flexWrap: 'wrap',
              gap: 0.5,
              justifyContent: { xs: 'flex-start', md: 'center' },
            }}
          >
            {navItems.map((item) => {
              const isActive =
                location.pathname === item.path ||
                (item.path !== '/' && location.pathname.startsWith(item.path))

              return (
                <Button
                  key={item.path}
                  color="inherit"
                  onClick={() => navigate(item.path)}
                  sx={{
                    px: 2,
                    py: 1,
                    borderRadius: 999,
                    fontSize: '0.85rem',
                    fontWeight: isActive ? 700 : 500,
                    textTransform: 'none',
                    transition: 'all 0.2s ease',
                    backgroundColor: isActive ? 'rgba(148, 163, 255, 0.18)' : 'transparent',
                    border: isActive ? '1px solid rgba(148, 163, 255, 0.4)' : '1px solid transparent',
                    color: '#f1f5f9',
                    '&:hover': {
                      backgroundColor: 'rgba(148, 163, 255, 0.22)',
                      borderColor: 'rgba(148, 163, 255, 0.4)',
                    },
                  }}
                >
                  {item.label}
                </Button>
              )
            })}
          </Box>
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 1.5 }}>
            <Tooltip title={t('navigation.languageToggle')}>
              <IconButton
                color="inherit"
                onClick={toggleLanguage}
                sx={{
                  color: '#e0f2fe',
                  '&:hover': {
                    backgroundColor: 'rgba(148, 163, 255, 0.18)',
                  },
                }}
              >
                <LanguageIcon fontSize="small" />
              </IconButton>
            </Tooltip>
            <Button
              color="inherit"
              onClick={logout}
              sx={{
                textTransform: 'none',
                fontWeight: 600,
                borderRadius: 999,
                px: 2.5,
                py: 1,
                backgroundColor: 'rgba(239, 68, 68, 0.15)',
                border: '1px solid rgba(248, 113, 113, 0.2)',
                '&:hover': {
                  backgroundColor: 'rgba(239, 68, 68, 0.25)',
                },
              }}
            >
              {t('navigation.logout')}
            </Button>
          </Box>
        </Toolbar>
      </Container>
    </AppBar>
  )
}

export default Navigation

