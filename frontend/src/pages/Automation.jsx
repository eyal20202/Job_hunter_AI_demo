import React, { useMemo, useState } from 'react'
import {
  Box,
  Container,
  Typography,
  Paper,
  Button,
  Stack,
  Chip,
  Divider,
  Grid,
  TextField,
  FormControl,
  InputLabel,
  Select,
  MenuItem,
  FormControlLabel,
  Switch,
  Slider,
  CircularProgress,
  Alert,
} from '@mui/material'
import { useQuery, useMutation, useQueryClient } from 'react-query'
import dayjs from 'dayjs'

import Navigation from '../components/Navigation'
import { useLanguage } from '../contexts/LanguageContext'
import dictionary from '../i18n/dictionary'
import api from '../services/api'

const DEFAULT_MIN_SCORE = 75

const Automation = () => {
  const { language } = useLanguage()
  const isHebrew = language === 'he'

  const copy = useMemo(() => dictionary[language]?.automation || dictionary.en.automation, [language])
  const sourceOptions = useMemo(
    () => dictionary[language]?.jobs?.resumeSourceOptions || dictionary.en.jobs.resumeSourceOptions,
    [language]
  )
  const reviewStatsCopy = useMemo(() => dictionary[language]?.jobs?.reviewStatsTitle, [language])

  const [createForm, setCreateForm] = useState({
    sources: sourceOptions.map((option) => option.value),
    minScore: DEFAULT_MIN_SCORE,
    automationEnabled: false,
    scheduleMinutes: 180,
    firstRunImmediate: true,
  })

  const [autoApplyForm, setAutoApplyForm] = useState({
    minScore: DEFAULT_MIN_SCORE,
    maxApplications: 10,
    confirmEach: true,
  })

  const [lastAutoApply, setLastAutoApply] = useState(null)

  const queryClient = useQueryClient()

  const sessionsQuery = useQuery(
    ['automationSessions'],
    async () => {
      const response = await api.get('/jobs/automation/sessions', {
        params: { skip: 0, limit: 50 },
      })
      return response.data
    },
    { refetchOnWindowFocus: false }
  )

  const createSessionMutation = useMutation(
    async (payload) => {
      const response = await api.post('/jobs/automation/sessions', payload)
      return response.data
    },
    {
      onSuccess: () => {
        queryClient.invalidateQueries(['automationSessions'])
      },
    }
  )

  const runSessionMutation = useMutation(
    async ({ sessionId }) => {
      const response = await api.post(`/jobs/automation/sessions/${sessionId}/run`)
      return response.data
    },
    {
      onSuccess: () => {
        queryClient.invalidateQueries(['automationSessions'])
      },
    }
  )

  const autoApplyMutation = useMutation(
    async (payload) => {
      const response = await api.post('/jobs/automation/auto-apply', payload)
      return response.data
    },
    {
      onSuccess: (data) => {
        setLastAutoApply(data)
      },
    }
  )

  const handleCreateSession = () => {
    createSessionMutation.mutate({
      sources: createForm.sources,
      min_match_score: createForm.minScore,
      automation_enabled: createForm.automationEnabled,
      schedule: {
        type: 'interval',
        minutes: createForm.scheduleMinutes,
        first_run_immediate: createForm.firstRunImmediate,
      },
    })
  }

  const handleRunSession = (sessionId) => {
    runSessionMutation.mutate({ sessionId })
  }

  const handleAutoApply = (confirmEach) => {
    autoApplyMutation.mutate({
      min_score: autoApplyForm.minScore,
      max_applications: autoApplyForm.maxApplications,
      confirm_each: confirmEach,
    })
  }

  const renderSessionCard = (session) => {
    const statusLabel = copy.sessionStatus[session.status] || session.status
    const scheduleMinutes = session.schedule?.minutes
    const nextRunText = session.next_run_at ? dayjs(session.next_run_at).format('DD/MM HH:mm') : copy.schedulePending

    return (
      <Paper
        key={session.id}
        elevation={0}
        sx={{
          p: 3,
          borderRadius: 3,
          border: '1px solid rgba(148, 163, 255, 0.25)',
          background: 'linear-gradient(135deg, rgba(37, 99, 235, 0.12) 0%, rgba(14, 165, 233, 0.12) 100%)',
        }}
      >
        <Stack spacing={2}>
          <Stack direction={{ xs: 'column', sm: 'row' }} justifyContent="space-between" spacing={2}>
            <Stack spacing={1}>
              <Typography variant="h6" fontWeight={700}>
                #{session.id} · {statusLabel}
              </Typography>
              <Stack direction="row" flexWrap="wrap" gap={1}>
                {session.sources?.map((source) => (
                  <Chip key={source} label={source} size="small" variant="outlined" />
                ))}
              </Stack>
            </Stack>
            <Stack direction="row" spacing={1}>
              <Stack spacing={0.5} sx={{ pr: 2, borderRight: '1px solid rgba(148,163,255,0.15)' }}>
                <Typography variant="caption" color="rgba(226,232,240,0.65)">
                  {copy.scheduleInterval}
                </Typography>
                <Typography variant="body2" color="rgba(226,232,240,0.85)">
                  {scheduleMinutes ? copy.scheduleIntervalMinutes.replace('{{minutes}}', scheduleMinutes) : '—'}
                </Typography>
                <Typography variant="caption" color="rgba(226,232,240,0.65)">
                  {copy.scheduleNextRun}
                </Typography>
                <Typography variant="body2" color="rgba(226,232,240,0.85)">
                  {nextRunText}
                </Typography>
              </Stack>
              <Button
                variant="contained"
                onClick={() => handleRunSession(session.id)}
                disabled={runSessionMutation.isLoading}
              >
                {copy.runNow}
              </Button>
            </Stack>
          </Stack>
          <Grid container spacing={2}>
            <Grid item xs={6} md={3}>
              <Typography variant="body2" color="rgba(226,232,240,0.7)">
                {copy.sessionStats.found}
              </Typography>
              <Typography variant="body1" fontWeight={600}>
                {session.total_jobs_found}
              </Typography>
            </Grid>
            <Grid item xs={6} md={3}>
              <Typography variant="body2" color="rgba(226,232,240,0.7)">
                {copy.sessionStats.saved}
              </Typography>
              <Typography variant="body1" fontWeight={600}>
                {session.total_jobs_saved}
              </Typography>
            </Grid>
            <Grid item xs={6} md={3}>
              <Typography variant="body2" color="rgba(226,232,240,0.7)">
                {copy.sessionStats.minScore}
              </Typography>
              <Typography variant="body1" fontWeight={600}>
                {session.min_match_score}
              </Typography>
            </Grid>
            <Grid item xs={6} md={3}>
              <Typography variant="body2" color="rgba(226,232,240,0.7)">
                {copy.sessionStats.lastRun}
              </Typography>
              <Typography variant="body2" color="rgba(226,232,240,0.7)">
                {session.last_run_at ? dayjs(session.last_run_at).format('DD/MM HH:mm') : copy.schedulePending}
              </Typography>
            </Grid>
          </Grid>
          {session.error_message ? (
            <Alert severity="error">{session.error_message}</Alert>
          ) : null}
        </Stack>
      </Paper>
    )
  }

  return (
    <>
      <Navigation />
      <Box
        sx={{
          minHeight: '100vh',
          py: 10,
          background:
            'radial-gradient(circle at 20% 20%, rgba(56, 189, 248, 0.15), transparent 55%), radial-gradient(circle at 80% 0%, rgba(99, 102, 241, 0.15), transparent 45%), linear-gradient(180deg, rgba(15, 23, 42, 0.95) 0%, rgba(15, 23, 42, 0.85) 100%)',
        }}
      >
        <Container maxWidth="lg">
          <Stack spacing={4}>
            <Paper
              elevation={0}
              sx={{
                p: { xs: 4, md: 5 },
                borderRadius: 4,
                border: '1px solid rgba(148, 163, 255, 0.25)',
                background:
                  'linear-gradient(135deg, rgba(13, 148, 136, 0.18) 0%, rgba(56, 189, 248, 0.18) 50%, rgba(94, 234, 212, 0.18) 100%)',
              }}
            >
              <Stack spacing={2}>
                <Typography variant="h4" fontWeight={700}>
                  {copy.heroTitle}
                </Typography>
                <Typography variant="body1" color="rgba(226,232,240,0.85)" maxWidth={720}>
                  {copy.heroSubtitle}
                </Typography>
              </Stack>
            </Paper>

            <Paper elevation={0} sx={{ p: 4, borderRadius: 3 }}>
              <Stack spacing={3}>
                <Box>
                  <Typography variant="h5" fontWeight={700}>
                    {copy.createSessionTitle}
                  </Typography>
                  <Typography variant="body2" color="rgba(226,232,240,0.75)">
                    {copy.createSessionDescription}
                  </Typography>
                </Box>
                <Grid container spacing={2}>
                  <Grid item xs={12} md={6}>
                    <FormControl fullWidth>
                      <InputLabel>{copy.sessionStats.minScore}</InputLabel>
                      <Select
                        multiple
                        value={createForm.sources}
                        label={copy.sessionStats.minScore}
                        onChange={(event) => {
                          const value = event.target.value
                          setCreateForm((prev) => ({
                            ...prev,
                            sources: typeof value === 'string' ? value.split(',') : value,
                          }))
                        }}
                        renderValue={(selected) =>
                          selected
                            .map((value) => sourceOptions.find((option) => option.value === value)?.label || value)
                            .join(', ')
                        }
                      >
                        {sourceOptions.map((option) => (
                          <MenuItem key={option.value} value={option.value}>
                            {option.label}
                          </MenuItem>
                        ))}
                      </Select>
                    </FormControl>
                  </Grid>
                  <Grid item xs={12} md={3}>
                    <Typography gutterBottom>{copy.autoApplyMinScore}</Typography>
                    <Slider
                      value={createForm.minScore}
                      onChange={(_, value) =>
                        setCreateForm((prev) => ({
                          ...prev,
                          minScore: Array.isArray(value) ? value[0] : value,
                        }))
                      }
                      step={5}
                      min={0}
                      max={100}
                      valueLabelDisplay="auto"
                    />
                  </Grid>
                  <Grid item xs={12} md={3}>
                    <FormControlLabel
                      control={
                        <Switch
                          checked={createForm.automationEnabled}
                          onChange={(event) =>
                            setCreateForm((prev) => ({
                              ...prev,
                              automationEnabled: event.target.checked,
                            }))
                          }
                        />
                      }
                      label={copy.autoApplyButtonSubmit}
                    />
                  </Grid>
                  <Grid item xs={12} md={3}>
                    <Typography gutterBottom>{copy.scheduleIntervalLabel}</Typography>
                    <Slider
                      value={createForm.scheduleMinutes}
                      onChange={(_, value) =>
                        setCreateForm((prev) => ({
                          ...prev,
                          scheduleMinutes: Array.isArray(value) ? value[0] : value,
                        }))
                      }
                      step={15}
                      min={15}
                      max={720}
                      valueLabelDisplay="auto"
                    />
                    <Typography variant="caption" color="rgba(226,232,240,0.7)">
                      {copy.scheduleIntervalMinutes.replace('{{minutes}}', createForm.scheduleMinutes)}
                    </Typography>
                  </Grid>
                  <Grid item xs={12} md={3}>
                    <FormControlLabel
                      control={
                        <Switch
                          checked={createForm.firstRunImmediate}
                          onChange={(event) =>
                            setCreateForm((prev) => ({
                              ...prev,
                              firstRunImmediate: event.target.checked,
                            }))
                          }
                        />
                      }
                      label={copy.scheduleImmediateRun}
                    />
                  </Grid>
                </Grid>
                <Button
                  variant="contained"
                  onClick={handleCreateSession}
                  disabled={createSessionMutation.isLoading}
                  sx={{ alignSelf: 'flex-start' }}
                >
                  {copy.createSessionButton}
                </Button>
              </Stack>
            </Paper>

            <Stack spacing={2}>
              <Typography variant="h5" fontWeight={700}>
                {copy.sessionListTitle}
              </Typography>
              {sessionsQuery.isLoading ? (
                <Box display="flex" justifyContent="center" py={6}>
                  <CircularProgress />
                </Box>
              ) : sessionsQuery.data?.length ? (
                <Stack spacing={2}>
                  {sessionsQuery.data.map((session) => renderSessionCard(session))}
                </Stack>
              ) : (
                <Alert severity="info">{copy.emptySessions}</Alert>
              )}
            </Stack>

            <Paper elevation={0} sx={{ p: 4, borderRadius: 3 }}>
              <Stack spacing={3}>
                <Box>
                  <Typography variant="h5" fontWeight={700}>
                    {copy.autoApplyTitle}
                  </Typography>
                  <Typography variant="body2" color="rgba(226,232,240,0.75)">
                    {copy.autoApplyDescription}
                  </Typography>
                </Box>
                <Grid container spacing={2}>
                  <Grid item xs={12} md={4}>
                    <Typography gutterBottom>{copy.autoApplyMinScore}</Typography>
                    <Slider
                      value={autoApplyForm.minScore}
                      onChange={(_, value) =>
                        setAutoApplyForm((prev) => ({
                          ...prev,
                          minScore: Array.isArray(value) ? value[0] : value,
                        }))
                      }
                      step={5}
                      min={0}
                      max={100}
                      valueLabelDisplay="auto"
                    />
                  </Grid>
                  <Grid item xs={12} md={4}>
                    <TextField
                      type="number"
                      label={copy.autoApplyMaxApplications}
                      value={autoApplyForm.maxApplications}
                      onChange={(event) =>
                        setAutoApplyForm((prev) => ({
                          ...prev,
                          maxApplications: Number(event.target.value || 1),
                        }))
                      }
                      fullWidth
                      InputProps={{ inputProps: { min: 1, max: 50 } }}
                    />
                  </Grid>
                  <Grid item xs={12} md={4}>
                    <FormControlLabel
                      control={
                        <Switch
                          checked={autoApplyForm.confirmEach}
                          onChange={(event) =>
                            setAutoApplyForm((prev) => ({
                              ...prev,
                              confirmEach: event.target.checked,
                            }))
                          }
                        />
                      }
                      label={copy.autoApplyConfirmEach}
                    />
                  </Grid>
                </Grid>
                <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2}>
                  <Button
                    variant="outlined"
                    onClick={() => handleAutoApply(true)}
                    disabled={autoApplyMutation.isLoading}
                  >
                    {copy.autoApplyButtonPreview}
                  </Button>
                  <Button
                    variant="contained"
                    onClick={() => handleAutoApply(false)}
                    disabled={autoApplyMutation.isLoading}
                    color="secondary"
                  >
                    {copy.autoApplyButtonSubmit}
                  </Button>
                </Stack>
                {lastAutoApply ? (
                  <Paper
                    elevation={0}
                    sx={{
                      p: 3,
                      borderRadius: 2,
                      border: '1px solid rgba(148, 163, 255, 0.18)',
                      background: 'rgba(15,23,42,0.6)',
                    }}
                  >
                    <Typography variant="subtitle1" fontWeight={600} gutterBottom>
                      {copy.lastResultTitle}
                    </Typography>
                    <Typography variant="body2" gutterBottom>
                      {autoApplyForm.confirmEach ? copy.lastResultPreview : copy.lastResultSuccess}
                    </Typography>
                    <Divider sx={{ my: 1.5, borderColor: 'rgba(148,163,255,0.1)' }} />
                    <Stack spacing={1.5}>
                      {lastAutoApply.results.map((result) => (
                        <Box
                          key={result.job_id}
                          sx={{
                            p: 1.5,
                            borderRadius: 2,
                            border: '1px solid rgba(148,163,255,0.15)',
                            background: 'rgba(2,6,23,0.6)',
                          }}
                        >
                          <Typography
                            variant="body2"
                            color={result.success ? '#bbf7d0' : '#f87171'}
                            sx={{ fontWeight: 600 }}
                          >
                            #{result.job_id} — {result.message}
                          </Typography>
                          {result.provider && (
                            <Typography variant="caption" color="rgba(226,232,240,0.7)">
                              {copy.autoApplyProviderPrefix}: {result.provider.toUpperCase()}
                            </Typography>
                          )}
                          {result.confirmation && (
                            <Typography variant="caption" sx={{ display: 'block', mt: 0.5 }}>
                              <a
                                href={result.confirmation}
                                target="_blank"
                                rel="noopener noreferrer"
                                style={{ color: '#93c5fd' }}
                              >
                                {copy.autoApplyConfirmation}
                              </a>
                            </Typography>
                          )}
                        </Box>
                      ))}
                    </Stack>
                  </Paper>
                ) : null}
              </Stack>
            </Paper>
          </Stack>
        </Container>
      </Box>
    </>
  )
}

export default Automation

