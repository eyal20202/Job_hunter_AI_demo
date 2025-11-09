import React, { useMemo, useState } from 'react'
import {
  Container,
  Typography,
  Box,
  Button,
  Chip,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Paper,
  IconButton,
  Tooltip,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  TextField,
  MenuItem,
  Select,
  FormControl,
  InputLabel,
  Stack,
  LinearProgress,
  Alert,
} from '@mui/material'
import { Edit, OpenInNew } from '@mui/icons-material'
import { useMutation, useQuery, useQueryClient } from 'react-query'

import Navigation from '../components/Navigation'
import { useLanguage } from '../contexts/LanguageContext'
import api from '../services/api'

const PRIORITY_OPTIONS = ['high', 'medium', 'low']
const STATUS_OPTIONS = ['saved', 'pending', 'submitted', 'interview', 'offer', 'rejected']

const formatDateTime = (value, locale) => {
  if (!value) return '—'
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return '—'
  return date.toLocaleString(locale)
}

const formatDateInput = (value) => {
  if (!value) return ''
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return ''
  const iso = date.toISOString()
  return iso.substring(0, 16)
}

const Applications = () => {
  const queryClient = useQueryClient()
  const { language, t } = useLanguage()
  const locale = language === 'he' ? 'he-IL' : 'en-US'
  const [selectedApplication, setSelectedApplication] = useState(null)
  const [formState, setFormState] = useState(null)
  const [successMessage, setSuccessMessage] = useState('')

  const { data: applications, isLoading } = useQuery('applications', async () => {
    const response = await api.get('/applications/')
    return response.data
  })

  const priorityOptions = useMemo(
    () =>
      PRIORITY_OPTIONS.map((value) => ({
        value,
        label: t(`applications.options.priority.${value}`),
      })),
    [language, t]
  )

  const statusOptions = useMemo(
    () =>
      STATUS_OPTIONS.map((value) => ({
        value,
        label: t(`applications.options.status.${value}`),
      })),
    [language, t]
  )

  const updateMutation = useMutation(
    ({ id, payload }) => api.put(`/applications/${id}`, payload),
    {
      onSuccess: () => {
        setSuccessMessage(t('applications.messages.success'))
        queryClient.invalidateQueries('applications')
        setSelectedApplication(null)
        setFormState(null)
      },
    }
  )

  const handleEdit = (application) => {
    setSelectedApplication(application)
    setFormState({
      status: application.status || 'pending',
      priority: application.priority || 'medium',
      notes: application.notes || '',
      additional_details: application.additional_details || '',
      applied_at: formatDateInput(application.applied_at),
      resume_submitted_at: formatDateInput(application.resume_submitted_at),
      next_interview_at: formatDateInput(application.next_interview_at),
    })
  }

  const handleDialogClose = () => {
    setSelectedApplication(null)
    setFormState(null)
  }

  const handleFormChange = (field, value) => {
    setFormState((prev) => ({
      ...prev,
      [field]: value,
    }))
  }

  const handleSubmit = () => {
    if (!selectedApplication || !formState) return
    updateMutation.mutate({
      id: selectedApplication.id,
      payload: {
        status: formState.status,
        priority: formState.priority,
        notes: formState.notes || null,
        additional_details: formState.additional_details || null,
        applied_at: formState.applied_at ? new Date(formState.applied_at).toISOString() : null,
        resume_submitted_at: formState.resume_submitted_at
          ? new Date(formState.resume_submitted_at).toISOString()
          : null,
        next_interview_at: formState.next_interview_at
          ? new Date(formState.next_interview_at).toISOString()
          : null,
      },
    })
  }

  const summary = useMemo(() => {
    if (!applications || applications.length === 0) {
      return { total: 0, pending: 0, interviews: 0, offers: 0 }
    }

    const total = applications.length
    const pending = applications.filter((app) => app.status === 'pending').length
    const interviews = applications.filter((app) => app.status === 'interview').length
    const offers = applications.filter((app) => app.status === 'offer').length

    return { total, pending, interviews, offers }
  }, [applications])

  return (
    <>
      <Navigation />

      <Container maxWidth="xl" sx={{ mt: 12, mb: 6 }}>
        <Box display="flex" alignItems="center" justifyContent="space-between" mb={3}>
          <Typography variant="h4" component="h1" fontWeight="bold">
            {t('applications.title')}
          </Typography>
        </Box>

        <Stack direction={{ xs: 'column', md: 'row' }} spacing={2} mb={3}>
          <Paper elevation={1} sx={{ p: 2, flex: 1 }}>
            <Typography variant="body2" color="textSecondary">
              {t('applications.summary.total')}
            </Typography>
            <Typography variant="h5" fontWeight="bold">
              {summary.total}
            </Typography>
          </Paper>
          <Paper elevation={1} sx={{ p: 2, flex: 1 }}>
            <Typography variant="body2" color="textSecondary">
              {t('applications.summary.inProgress')}
            </Typography>
            <Typography variant="h5" fontWeight="bold">
              {summary.pending}
            </Typography>
          </Paper>
          <Paper elevation={1} sx={{ p: 2, flex: 1 }}>
            <Typography variant="body2" color="textSecondary">
              {t('applications.summary.interviews')}
            </Typography>
            <Typography variant="h5" fontWeight="bold">
              {summary.interviews}
            </Typography>
          </Paper>
          <Paper elevation={1} sx={{ p: 2, flex: 1 }}>
            <Typography variant="body2" color="textSecondary">
              {t('applications.summary.offers')}
            </Typography>
            <Typography variant="h5" fontWeight="bold">
              {summary.offers}
            </Typography>
          </Paper>
        </Stack>

        {successMessage && (
          <Alert severity="success" sx={{ mb: 2 }} onClose={() => setSuccessMessage('')}>
            {successMessage}
          </Alert>
        )}

        {isLoading ? (
          <LinearProgress />
        ) : applications && applications.length > 0 ? (
          <TableContainer component={Paper} elevation={2}>
            <Table>
              <TableHead>
                <TableRow>
                  <TableCell>{t('applications.headers.company')}</TableCell>
                  <TableCell>{t('applications.headers.priority')}</TableCell>
                  <TableCell>{t('applications.headers.status')}</TableCell>
                  <TableCell>{t('applications.headers.role')}</TableCell>
                  <TableCell>{t('applications.headers.link')}</TableCell>
                  <TableCell>{t('applications.headers.nextInterview')}</TableCell>
                  <TableCell>{t('applications.headers.resumeSubmitted')}</TableCell>
                  <TableCell>{t('applications.headers.details')}</TableCell>
                  <TableCell>{t('applications.headers.notes')}</TableCell>
                  <TableCell align="right">{t('applications.actions')}</TableCell>
                </TableRow>
              </TableHead>
              <TableBody>
                {applications.map((application) => (
                  <TableRow key={application.id} hover>
                    <TableCell>
                      <Box>
                        <Typography fontWeight="bold">
                          {application.job?.company || `Job ID: ${application.job_id}`}
                        </Typography>
                        <Typography variant="body2" color="textSecondary">
                          {application.job?.title || '—'}
                        </Typography>
                      </Box>
                    </TableCell>
                    <TableCell>
                      <Chip
                        label={t(`applications.options.priority.${application.priority || 'medium'}`)}
                        color={
                          application.priority === 'high'
                            ? 'error'
                            : application.priority === 'low'
                            ? 'default'
                            : 'primary'
                        }
                        size="small"
                      />
                    </TableCell>
                    <TableCell>
                      <Chip
                        label={t(`applications.options.status.${application.status || 'pending'}`)}
                        color={
                          application.status === 'offer'
                            ? 'success'
                            : application.status === 'interview'
                            ? 'warning'
                            : application.status === 'rejected'
                            ? 'error'
                            : 'default'
                        }
                        size="small"
                      />
                    </TableCell>
                    <TableCell>
                      <Typography variant="body2">
                        {application.job?.title || '—'}
                      </Typography>
                      {application.job?.location && (
                        <Typography variant="caption" color="textSecondary">
                          {application.job.location}
                        </Typography>
                      )}
                    </TableCell>
                    <TableCell>
                      {application.job?.application_url ? (
                        <Tooltip title={t('applications.tooltips.openJob')}>
                          <IconButton
                            component="a"
                            href={application.job.application_url}
                            target="_blank"
                            rel="noopener noreferrer"
                            size="small"
                          >
                            <OpenInNew fontSize="small" />
                          </IconButton>
                        </Tooltip>
                      ) : (
                        '—'
                      )}
                    </TableCell>
                    <TableCell>{formatDateTime(application.next_interview_at, locale)}</TableCell>
                    <TableCell>{formatDateTime(application.resume_submitted_at, locale)}</TableCell>
                    <TableCell>{application.additional_details || '—'}</TableCell>
                    <TableCell>{application.notes || '—'}</TableCell>
                    <TableCell align="right">
                      <Tooltip title={t('applications.tooltips.edit')}>
                        <IconButton onClick={() => handleEdit(application)} size="small">
                          <Edit fontSize="small" />
                        </IconButton>
                      </Tooltip>
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </TableContainer>
        ) : (
          <Alert severity="info">{t('applications.messages.empty')}</Alert>
        )}

        <Dialog open={!!selectedApplication} onClose={handleDialogClose} maxWidth="sm" fullWidth>
          <DialogTitle>{t('applications.dialogTitle')}</DialogTitle>
          <DialogContent dividers>
            {formState ? (
              <Stack spacing={2}>
                <FormControl fullWidth>
                  <InputLabel>{t('applications.headers.status')}</InputLabel>
                  <Select
                    label={t('applications.headers.status')}
                    value={formState.status}
                    onChange={(event) => handleFormChange('status', event.target.value)}
                  >
                    {statusOptions.map((option) => (
                      <MenuItem key={option.value} value={option.value}>
                        {option.label}
                      </MenuItem>
                    ))}
                  </Select>
                </FormControl>
                <FormControl fullWidth>
                  <InputLabel>{t('applications.headers.priority')}</InputLabel>
                  <Select
                    label={t('applications.headers.priority')}
                    value={formState.priority}
                    onChange={(event) => handleFormChange('priority', event.target.value)}
                  >
                    {priorityOptions.map((option) => (
                      <MenuItem key={option.value} value={option.value}>
                        {option.label}
                      </MenuItem>
                    ))}
                  </Select>
                </FormControl>
                <TextField
                  label={t('applications.headers.nextInterview')}
                  type="datetime-local"
                  InputLabelProps={{ shrink: true }}
                  value={formState.next_interview_at}
                  onChange={(event) => handleFormChange('next_interview_at', event.target.value)}
                />
                <TextField
                  label={t('applications.headers.resumeSubmitted')}
                  type="datetime-local"
                  InputLabelProps={{ shrink: true }}
                  value={formState.resume_submitted_at}
                  onChange={(event) => handleFormChange('resume_submitted_at', event.target.value)}
                />
                <TextField
                  label={t('applications.headers.notes')}
                  multiline
                  minRows={2}
                  value={formState.notes}
                  onChange={(event) => handleFormChange('notes', event.target.value)}
                />
                <TextField
                  label={t('applications.headers.details')}
                  multiline
                  minRows={2}
                  value={formState.additional_details}
                  onChange={(event) => handleFormChange('additional_details', event.target.value)}
                />
              </Stack>
            ) : null}
          </DialogContent>
          <DialogActions>
            <Button onClick={handleDialogClose} color="inherit">
              {t('applications.form.cancel')}
            </Button>
            <Button onClick={handleSubmit} variant="contained" disabled={updateMutation.isLoading}>
              {updateMutation.isLoading ? t('applications.form.saving') : t('applications.form.save')}
            </Button>
          </DialogActions>
        </Dialog>
      </Container>
    </>
  )
}

export default Applications

