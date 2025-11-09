import React, { useMemo } from 'react'
import {
  Container,
  Box,
  Typography,
  Grid,
  Paper,
  Chip,
  Divider,
  List,
  ListItem,
  ListItemIcon,
  ListItemText,
  Button,
  Stack,
} from '@mui/material'
import {
  RocketLaunch,
  UploadFile,
  Search,
  AutoAwesome,
  TaskAlt,
  NotificationsActive,
  Shield,
} from '@mui/icons-material'
import Navigation from '../components/Navigation'
import { useLanguage } from '../contexts/LanguageContext'
import dictionary from '../i18n/dictionary'

const Guide = () => {
  const { language } = useLanguage()

  const { hero, sections, roadmap } = useMemo(() => {
    const fallback = dictionary.en.guide
    const localized = dictionary[language]?.guide

    const resolvedHero = {
      ...fallback.hero,
      ...(localized?.hero || {}),
      chips: localized?.hero?.chips || fallback.hero.chips,
    }

    const resolvedSections = localized?.sections || fallback.sections
    const resolvedRoadmap = {
      title: localized?.roadmap?.title || fallback.roadmap.title,
      items: localized?.roadmap?.items || fallback.roadmap.items,
    }

    return {
      hero: resolvedHero,
      sections: resolvedSections,
      roadmap: resolvedRoadmap,
    }
  }, [language])

  const iconMap = {
    UploadFile,
    Search,
    AutoAwesome,
    TaskAlt,
    NotificationsActive,
    Shield,
  }

  return (
    <>
      <Navigation />
      <Box
        sx={{
          minHeight: '100vh',
          pt: 12,
          pb: 8,
          background:
            'radial-gradient(circle at 10% 20%, rgba(37, 99, 235, 0.25), transparent 45%), radial-gradient(circle at 90% 30%, rgba(236, 72, 153, 0.15), transparent 50%), linear-gradient(180deg, rgba(12, 31, 48, 0.95) 0%, rgba(9, 20, 33, 0.9) 100%)',
        }}
      >
        <Container maxWidth="lg">
          <Paper
            elevation={0}
            sx={{
              p: { xs: 4, md: 6 },
              mb: 6,
              borderRadius: 4,
              border: '1px solid rgba(148, 163, 255, 0.18)',
              background:
                'linear-gradient(135deg, rgba(13, 148, 136, 0.2) 0%, rgba(29, 78, 216, 0.15) 45%, rgba(30, 64, 175, 0.22) 100%)',
              backdropFilter: 'blur(22px)',
              position: 'relative',
              overflow: 'hidden',
            }}
          >
            <Box
              sx={{
                position: 'absolute',
                inset: 0,
                opacity: 0.22,
                background:
                  'radial-gradient(circle at 15% 15%, rgba(255, 255, 255, 0.28), transparent 40%), radial-gradient(circle at 80% 90%, rgba(14, 165, 233, 0.25), transparent 50%)',
              }}
            />
            <Stack spacing={3} position="relative" zIndex={1}>
              <Stack direction="row" spacing={1} alignItems="center">
                <RocketLaunch color="secondary" />
                <Typography variant="overline" sx={{ letterSpacing: 3, color: '#f0f9ff' }}>
                  {hero.eyebrow}
                </Typography>
              </Stack>
              <Typography variant="h3" sx={{ fontWeight: 700, color: '#ffffff', maxWidth: '720px' }}>
                {hero.title}
              </Typography>
              <Typography variant="h6" sx={{ color: 'rgba(226, 232, 240, 0.92)', maxWidth: '720px' }}>
                {hero.subtitle}
              </Typography>
              <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2}>
                {hero.chips.map((chip) => (
                  <Chip
                    key={chip}
                    label={chip}
                    color="primary"
                    sx={{ bgcolor: 'rgba(236, 72, 153, 0.18)', color: '#fdf2f8' }}
                  />
                ))}
              </Stack>
              <Button
                variant="contained"
                color="secondary"
                size="large"
                sx={{ alignSelf: { xs: 'stretch', sm: 'flex-start' }, mt: 2, textTransform: 'none', fontWeight: 600 }}
                href="/jobs"
              >
                {hero.cta}
              </Button>
            </Stack>
          </Paper>

          <Grid container spacing={4}>
            {sections.map((section) => {
              const IconComponent = iconMap[section.icon] || UploadFile
              return (
                <Grid item xs={12} md={6} key={section.title}>
                  <Paper
                    elevation={0}
                    sx={{
                      p: 4,
                      height: '100%',
                      borderRadius: 3,
                      border: '1px solid rgba(255, 255, 255, 0.06)',
                      background:
                        'linear-gradient(145deg, rgba(15, 23, 42, 0.75) 0%, rgba(30, 41, 59, 0.9) 100%)',
                      boxShadow: '0 18px 36px rgba(15, 23, 42, 0.4)',
                    }}
                  >
                    <Stack direction="row" spacing={2} alignItems="center" mb={2}>
                      <IconComponent color="primary" />
                      <Typography variant="h5" sx={{ fontWeight: 700, color: '#e0f2fe' }}>
                        {section.title}
                      </Typography>
                    </Stack>
                    <Typography variant="body1" sx={{ color: 'rgba(226, 232, 240, 0.85)' }}>
                      {section.description}
                    </Typography>
                    <Divider sx={{ my: 3, borderColor: 'rgba(148, 163, 255, 0.18)' }} />
                    <List dense>
                      {section.highlights.map((item) => (
                        <ListItem key={item} sx={{ px: 0 }}>
                          <ListItemIcon sx={{ minWidth: 36 }}>
                            <TaskAlt fontSize="small" sx={{ color: '#38bdf8' }} />
                          </ListItemIcon>
                          <ListItemText
                            primary={item}
                            primaryTypographyProps={{ sx: { color: 'rgba(226, 232, 240, 0.9)' } }}
                          />
                        </ListItem>
                      ))}
                    </List>
                  </Paper>
                </Grid>
              )
            })}
          </Grid>

          <Paper
            elevation={0}
            sx={{
              mt: 6,
              p: { xs: 4, md: 6 },
              borderRadius: 4,
              border: '1px solid rgba(148, 163, 255, 0.18)',
              background:
                'linear-gradient(135deg, rgba(37, 99, 235, 0.25) 0%, rgba(124, 58, 237, 0.15) 100%)',
              backdropFilter: 'blur(18px)',
            }}
          >
            <Stack spacing={3}>
              <Typography variant="h4" sx={{ fontWeight: 700, color: '#f8fafc' }}>
                {roadmap.title}
              </Typography>
              <List>
                {roadmap.items.map((item) => (
                  <ListItem key={item}>
                    <ListItemIcon>
                      <RocketLaunch sx={{ color: '#4ade80' }} />
                    </ListItemIcon>
                    <ListItemText
                      primary={item}
                      primaryTypographyProps={{ sx: { color: 'rgba(248, 250, 252, 0.95)' } }}
                    />
                  </ListItem>
                ))}
              </List>
            </Stack>
          </Paper>
        </Container>
      </Box>
    </>
  )
}

export default Guide

