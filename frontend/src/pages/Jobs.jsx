import React, { useEffect, useMemo, useRef, useState } from 'react'
import {
  Container,
  Typography,
  Box,
  Card,
  CardContent,
  CardActions,
  Button,
  TextField,
  Grid,
  Chip,
  Paper,
  InputAdornment,
  IconButton,
  Select,
  MenuItem,
  FormControl,
  InputLabel,
  Pagination,
  CircularProgress,
  Alert,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  LinearProgress,
  Divider,
  Stack,
  Tooltip,
  FormHelperText,
  FormControlLabel,
  Switch,
  ListItemText,
  Checkbox,
} from '@mui/material'
import {
  Search,
  LocationOn,
  Business,
  Work,
  AccessTime,
  AttachMoney,
  OpenInNew,
  CloudSync,
  TaskAlt,
  AutoAwesome,
  Public,
  Refresh,
  CheckCircle,
  Block,
  Undo,
} from '@mui/icons-material'
import { useQuery, useMutation, useQueryClient } from 'react-query'
import api from '../services/api'
import Navigation from '../components/Navigation'
import { useLanguage } from '../contexts/LanguageContext'
import dictionary from '../i18n/dictionary'

const Jobs = () => {
  const { language } = useLanguage()
  const isHebrew = language === 'he'
  const copy = useMemo(() => dictionary[language]?.jobs || dictionary.en.jobs, [language])
  const formatText = useMemo(
    () => (template, value) => (template || '').replace('{{count}}', value).replace('{{query}}', value),
    [copy]
  )
  const sourcesList = copy.sourcesInfo || []
  const resumeSourceOptions = useMemo(() => copy.resumeSourceOptions || [], [copy])

  const queryClient = useQueryClient()
  const [page, setPage] = useState(1)
  const [searchQuery, setSearchQuery] = useState('')
  const [filters, setFilters] = useState({
    location: 'Israel',
    job_type: '', 
    company: '',
    source: '',
    review_status: '',
  })
  const [selectedJob, setSelectedJob] = useState(null)
  const [dialogOpen, setDialogOpen] = useState(false)
  const [scrapeDialogOpen, setScrapeDialogOpen] = useState(false)
  const [scrapeForm, setScrapeForm] = useState({
    source: 'alljobs',
    search_query: '',
    location: 'Israel'
  })
  const [resumeDialogOpen, setResumeDialogOpen] = useState(false)
  const [resumeSearchForm, setResumeSearchForm] = useState({
    sources: [
      'linkedin',
      'alljobs',
      'drushim',
      'jobmaster',
      'comeet',
      'indeed',
      'medulla',
      'startup_israel',
      'remotive',
      'arbeitnow',
      'remoteok',
      'themuse',
    ],
    search_query: '',
    location: 'Israel',
    max_keywords: 5,
    per_source_limit: 25,
    include_resume_keywords: true,
  })
  const [liveResults, setLiveResults] = useState(null)
  const [resumeSearchError, setResumeSearchError] = useState(null)
  const [liveSearchStatus, setLiveSearchStatus] = useState({})
  const [isStreaming, setIsStreaming] = useState(false)
  const streamControllerRef = useRef(null)
  const liveJobIdsRef = useRef(new Set())
  const [applicationAction, setApplicationAction] = useState(null)
  const [reviewContext, setReviewContext] = useState({ jobId: null, action: null })
  const [matchedPage, setMatchedPage] = useState(1)

  const apiBaseUrl = useMemo(() => {
    const raw = (import.meta?.env?.VITE_API_URL || '/api/v1').trim()
    if (!raw) {
      return '/api/v1'
    }
    return raw.endsWith('/') ? raw.slice(0, -1) : raw
  }, [])

  const isIsraelLocation = useMemo(() => {
    const locationKeywords = [
      'israel',
      'tel aviv',
      'tel-aviv',
      'jerusalem',
      'haifa',
      'herzliya',
      'netanya',
      'beer sheva',
      'beersheba',
      'rishon lezion',
      'ramat gan',
      'petah tikva',
      'remote - israel',
      'israel (remote)',
      'remote (israel)',
      'raanana',
    ]
    const locationKeywordsHebrew = [
      'ישראל',
      'תל אביב',
      'תל־אביב',
      'ירושלים',
      'חיפה',
      'הרצליה',
      'נתניה',
      'באר שבע',
      'רמת גן',
      'פתח תקווה',
      'פתח־תקווה',
      'רעננה',
      'רחובות',
      'אשדוד',
      'מודיעין',
    ]

    return (location) => {
      if (!location) {
        return false
      }
      const value = String(location)
      const lower = value.toLowerCase()
      return (
        locationKeywords.some((keyword) => lower.includes(keyword)) ||
        locationKeywordsHebrew.some((keyword) => value.includes(keyword))
      )
    }
  }, [])

  useEffect(() => {
    return () => {
      if (streamControllerRef.current) {
        streamControllerRef.current.abort()
      }
    }
  }, [])

  const itemsPerPage = 12

  const { data: jobsData, isLoading, error, refetch } = useQuery(
    ['jobs', filters, searchQuery, page],
    async () => {
      const params = new URLSearchParams()
      if (filters.location) params.append('location', filters.location)
      if (filters.job_type) params.append('job_type', filters.job_type)
      if (filters.company) params.append('company', filters.company)
      if (filters.source) params.append('source', filters.source)
      if (filters.review_status) params.append('review_status', filters.review_status)
      if (searchQuery) params.append('search', searchQuery)
      params.append('skip', ((page - 1) * itemsPerPage).toString())
      params.append('limit', itemsPerPage.toString())
      const response = await api.get(`/jobs/?${params.toString()}`)
      return response.data
    },
    {
      retry: 1,
      refetchOnWindowFocus: false,
    }
  )

  const {
    data: matchedJobsData,
    isLoading: matchedLoading,
    error: matchedError,
    refetch: refetchMatched,
  } = useQuery(
    ['matchedJobs'],
    async () => {
      const response = await api.get('/jobs/matched?skip=0&limit=100')
      return response.data
    },
    {
      retry: 1,
      refetchOnWindowFocus: false,
    }
  )

  const uniqueSystemJobs = useMemo(() => {
    if (!jobsData?.items) {
      return []
    }
    const seen = new Set()
    return jobsData.items.filter((job) => {
      if (!isIsraelLocation(job.location)) {
        return false
      }

      const key = `${job.title || ''}|${job.company || ''}|${job.location || ''}|${job.source || ''}`
      if (seen.has(key)) {
        return false
      }
      seen.add(key)
      return true
    })
  }, [jobsData, isIsraelLocation])

  const matchedJobs = useMemo(() => {
    if (!matchedJobsData?.items) {
      return []
    }
    const seen = new Set()
    return matchedJobsData.items
      .filter((job) => isIsraelLocation(job.location))
      .filter((job) => {
        const key = `${job.title || ''}|${job.company || ''}|${job.location || ''}|${job.source || ''}`
        if (seen.has(key)) {
          return false
        }
        seen.add(key)
        return true
      })
  }, [matchedJobsData, isIsraelLocation])

  const pagedMatchedJobs = useMemo(() => {
    const start = (matchedPage - 1) * itemsPerPage
    return matchedJobs.slice(start, start + itemsPerPage)
  }, [matchedJobs, matchedPage])

  useEffect(() => {
    const totalPages = Math.max(1, Math.ceil(Math.max(matchedJobs.length, 1) / itemsPerPage))
    if (matchedPage > totalPages) {
      setMatchedPage(totalPages)
    }
  }, [matchedJobs.length, matchedPage])

  const { data: reviewStatsData } = useQuery(
    ['jobReviewStats'],
    async () => {
      const response = await api.get('/jobs/review-stats')
      return response.data
    },
    {
      refetchOnWindowFocus: false,
    }
  )

  const reviewStats = reviewStatsData || { pending: 0, approved: 0, skipped: 0, total: 0 }

  const resumeSearchMutation = useMutation(
    async (payload) => {
      if (isStreaming) {
        return null
      }
      const response = await api.post('/jobs/resume-search', payload)
      return response.data
    },
    {
      onMutate: () => {
        setResumeSearchError(null)
        setLiveResults(null)
        setLiveSearchStatus({})
      },
      onSuccess: (data) => {
        if (data && !isStreaming) {
          const filteredItems = (data.items || []).filter((job) => isIsraelLocation(job.location))
          setLiveResults({
            ...data,
            items: filteredItems,
            total: filteredItems.length,
            metadata: {
              ...(data.metadata || {}),
              jobs_collected: filteredItems.length,
              location: 'Israel',
            },
            type: 'batch',
          })
        }
        setResumeDialogOpen(false)
        setResumeSearchForm((prev) => ({
          ...prev,
          search_query: '',
        }))
      },
      onError: (error) => {
        setResumeSearchError(error.response?.data?.detail || copy.streamingErrors.generic)
      },
    }
  )

  const scrapeMutation = useMutation(
    async (data) => {
      const response = await api.post('/jobs/scrape', data)
      return response.data
    },
    {
      onSuccess: () => {
        queryClient.invalidateQueries('jobs')
        queryClient.invalidateQueries('matchedJobs')
        setScrapeDialogOpen(false)
        setScrapeForm({ source: 'alljobs', search_query: '', location: 'Israel' })
        alert('הפעלנו עבורך חיפוש. התוצאות יתעדכנו בעוד מספר דקות.')
      },
    }
  )

  const applicationMutation = useMutation(
    async ({ jobId, status, method, priority, resumeSubmittedAt, notes, additionalDetails }) => {
      const response = await api.post('/applications/', {
        job_id: jobId,
        status,
        application_method: method,
        priority,
        resume_submitted_at: resumeSubmittedAt,
        notes,
        additional_details: additionalDetails,
      })
      return response.data
    },
    {
      onSuccess: (_, variables) => {
        queryClient.invalidateQueries('applications')
        const message =
          variables.status === 'saved'
            ? 'המשרה נוספה לרשימת המעקב שלך.'
            : 'פתחנו עבורך מעקב אחר המשרה.'
        alert(message)
        setApplicationAction(null)
      },
      onError: (error) => {
        alert(error.response?.data?.detail || 'אירעה שגיאה בעת עדכון המשרה.')
        setApplicationAction(null)
      },
    }
  )

  const reviewMutation = useMutation(
    async ({ jobId, action }) => {
      const response = await api.post(`/jobs/${jobId}/review`, { action })
      return { data: response.data, action, jobId }
    },
    {
      onSuccess: ({ data, action, jobId }) => {
        queryClient.invalidateQueries('jobs')
        queryClient.invalidateQueries('jobReviewStats')
        queryClient.invalidateQueries('matchedJobs')
        setLiveResults((prev) => {
          if (!prev || !prev.items) {
            return prev
          }
          return {
            ...prev,
            items: prev.items.map((item) =>
              item.id === data.id
                ? {
                    ...item,
                    review_status: data.review_status,
                    reviewed_at: data.reviewed_at,
                    reviewed_by_id: data.reviewed_by_id,
                  }
                : item
            ),
          }
        })
        alert(copy.reviewSuccess?.[action] || copy.reviewSuccess?.approve)
      },
      onError: (error) => {
        alert(error.response?.data?.detail || copy.reviewErrorGeneric)
      },
      onSettled: () => {
        setReviewContext({ jobId: null, action: null })
      },
    }
  )

  const handleApplicationAction = (job, action) => {
    const isSave = action === 'save'
    const confirmation = isSave ? copy.confirmSave : copy.confirmTrack
    if (!window.confirm(confirmation)) {
      return
    }
    setApplicationAction(action)
    applicationMutation.mutate({
      jobId: job.id,
      status: isSave ? 'saved' : 'pending',
      method: isSave ? 'shortlist' : 'manual',
      priority: isSave ? 'medium' : 'high',
      resumeSubmittedAt: isSave ? null : new Date().toISOString(),
      notes: isSave ? copy.notesSaved : copy.notesTracking,
      additionalDetails: [job.company, job.source].filter(Boolean).join(' · ') || null,
    })
  }

  const handleReviewAction = (job, action) => {
    const confirmMessage = copy.reviewConfirm?.[action] || copy.reviewConfirm?.approve
    if (!window.confirm(confirmMessage)) {
      return
    }
    setReviewContext({ jobId: job.id, action })
    reviewMutation.mutate({ jobId: job.id, action })
  }

  const handleScrape = () => {
    if (!scrapeForm.search_query.trim()) {
      alert(copy.alertEnterSearch)
      return
    }
    scrapeMutation.mutate({
      ...scrapeForm,
      location: 'Israel',
    })
  }

  const stopStreamingSearch = () => {
    if (streamControllerRef.current) {
      streamControllerRef.current.abort()
      streamControllerRef.current = null
    }
    setIsStreaming(false)
  }

  const startStreamingSearch = async (payload) => {
    if (isStreaming) {
      return
    }

    if (streamControllerRef.current) {
      streamControllerRef.current.abort()
    }

    const controller = new AbortController()
    streamControllerRef.current = controller
    liveJobIdsRef.current = new Set()

    const initialStatus = {}
    ;(payload.sources || []).forEach((source) => {
      initialStatus[source] = 'running'
    })

    setResumeDialogOpen(false)
    setResumeSearchError(null)
    setLiveSearchStatus(initialStatus)
    setIsStreaming(true)
    setLiveResults({
      type: 'stream',
      items: [],
      metadata: {
        search_query: payload.search_query || '',
        location: payload.location || 'Israel',
        sources: payload.sources || [],
        keywords: [],
        jobs_collected: 0,
        jobs_saved: 0,
      },
    })

    const token = localStorage.getItem('token')
    const headers = {
      'Content-Type': 'application/json',
    }
    if (token) {
      headers.Authorization = `Bearer ${token}`
    }

    const normalizeStatus = (status) => {
      if (!status) {
        return 'running'
      }
      const lower = status.toLowerCase()
      if (['started', 'processing', 'running', 'in_progress', 'pending'].includes(lower)) {
        return 'running'
      }
      if (['complete', 'completed', 'done', 'success'].includes(lower)) {
        return 'completed'
      }
      if (['failed', 'error', 'errored'].includes(lower)) {
        return 'failed'
      }
      if (['cancelled', 'canceled', 'aborted', 'stopped'].includes(lower)) {
        return 'cancelled'
      }
      return lower
    }

    const processEvent = (event) => {
      if (!event) {
        return
      }

      const eventType = event.type
      if (eventType === 'status') {
        const sourceKey = event.source || 'unknown'
        const normalizedStatus = normalizeStatus(event.status)
        setLiveSearchStatus((prev) => ({
          ...prev,
          [sourceKey]: normalizedStatus,
        }))
      } else if (eventType === 'job' && event.job) {
        const job = event.job
        if (!isIsraelLocation(job.location)) {
          return
        }
        const key = job.id || job.source_url || `${job.company || ''}|${job.title || ''}|${job.location || ''}`
        if (liveJobIdsRef.current.has(key)) {
          return
        }
        liveJobIdsRef.current.add(key)
        setLiveResults((prev) => {
          const previousItems = prev?.items || []
          const nextItems = [...previousItems, job]
          const baseMetadata = prev?.metadata || {
            search_query: payload.search_query || '',
            location: payload.location || 'Israel',
            sources: payload.sources || [],
            keywords: [],
            jobs_saved: 0,
          }
          return {
            type: 'stream',
            items: nextItems,
            metadata: {
              ...baseMetadata,
              keywords: baseMetadata.keywords || [],
              jobs_saved: baseMetadata.jobs_saved ?? 0,
              jobs_collected: nextItems.length,
            },
          }
        })
      } else if (eventType === 'summary') {
        setLiveResults((prev) => {
          const previousItems = prev?.items || []
          const previousMetadata = prev?.metadata || {}
          return {
            type: 'stream',
            items: previousItems,
            metadata: {
              ...previousMetadata,
              ...(event.metadata || {}),
              keywords: event.keywords || previousMetadata.keywords || [],
              sources: event.sources || previousMetadata.sources || payload.sources || [],
              search_query:
                event.search_query ?? previousMetadata.search_query ?? payload.search_query ?? '',
              location: event.location ?? previousMetadata.location ?? payload.location ?? 'Israel',
              jobs_collected: event.jobs_collected ?? previousMetadata.jobs_collected ?? previousItems.length,
              jobs_saved: event.jobs_saved ?? previousMetadata.jobs_saved ?? 0,
            },
          }
        })
      } else if (eventType === 'error') {
        setResumeSearchError(
          event.detail || event.message || copy.streamingErrors?.generic || 'Search failed'
        )
        if (event.source) {
          setLiveSearchStatus((prev) => ({
            ...prev,
            [event.source]: 'failed',
          }))
        }
      }
    }

    try {
      const response = await fetch(`${apiBaseUrl}/jobs/resume-search/stream`, {
        method: 'POST',
        headers,
        body: JSON.stringify(payload),
        signal: controller.signal,
      })

      if (!response.ok) {
        const text = await response.text()
        throw new Error(text || copy.streamingErrors?.generic || 'Streaming search failed')
      }

      const reader = response.body?.getReader()
      if (!reader) {
        throw new Error(copy.streamingErrors?.noStream || 'Streaming is not supported in this browser')
      }

      const decoder = new TextDecoder('utf-8')
      let buffer = ''

      while (true) {
        const { value, done } = await reader.read()
        if (done) {
          break
        }

        buffer += decoder.decode(value, { stream: true })
        const lines = buffer.split('\n')
        buffer = lines.pop() || ''

        lines.forEach((line) => {
          const trimmed = line.trim()
          if (!trimmed) {
            return
          }
          try {
            const event = JSON.parse(trimmed)
            processEvent(event)
          } catch (err) {
            console.error('Failed to parse stream event', err, line)
          }
        })
      }

      if (buffer.trim()) {
        try {
          processEvent(JSON.parse(buffer.trim()))
        } catch (err) {
          console.error('Failed to parse trailing stream event', err, buffer)
        }
      }

      setLiveSearchStatus((prev) => {
        const updated = { ...prev }
        Object.keys(updated).forEach((source) => {
          if (updated[source] === 'running') {
            updated[source] = 'completed'
          }
        })
        return updated
      })
    } catch (error) {
      if (error.name !== 'AbortError') {
        console.error('Live search error:', error)
        setResumeSearchError(
          error.message || copy.streamingErrors?.generic || 'Streaming search failed'
        )
      } else {
        setLiveSearchStatus((prev) => {
          const updated = { ...prev }
          Object.keys(updated).forEach((source) => {
            if (updated[source] === 'running') {
              updated[source] = 'cancelled'
            }
          })
          return updated
        })
      }
    } finally {
      streamControllerRef.current = null
      setIsStreaming(false)
    }
  }

  const handleResumeSearch = (useStreaming = false) => {
    if (!resumeSearchForm.sources || resumeSearchForm.sources.length === 0) {
      alert(copy.alertSelectSource)
      return
    }
    if (!resumeSearchForm.include_resume_keywords && !resumeSearchForm.search_query.trim()) {
      alert(copy.alertProvideKeyword)
      return
    }

    const payload = { ...resumeSearchForm, location: resumeSearchForm.location || 'Israel' }

    if (useStreaming) {
      startStreamingSearch(payload)
    } else {
      resumeSearchMutation.mutate(payload)
    }
  }

  const handleSearch = (e) => {
    if (e.key === 'Enter') {
      // Filter jobs by search query
      setFilters({ ...filters, company: searchQuery })
    }
  }

  const JobCard = ({ job, isMatched = false, highlight = false }) => {
    const reviewStatus = (job.review_status || 'pending').toLowerCase()
    const reviewLabel = copy.reviewStatus?.[reviewStatus] || reviewStatus
    const reviewChipColor = reviewStatus === 'approved' ? 'success' : reviewStatus === 'skipped' ? 'warning' : 'default'
    const reviewVariant = reviewStatus === 'pending' ? 'outlined' : 'filled'
    const isReviewing = reviewMutation.isLoading && reviewContext.jobId === job.id
    const showResetReview = reviewStatus !== 'pending'
    const matchedRequired = job.matched_required || job.matched_keywords || job.matchedKeywords || []
    const matchedPreferred = job.matched_preferred || job.matchedPreferred || []
    const matchedLocations = job.matched_locations || job.matchedLocations || []
    const matchedJobTypes = job.matched_job_types || job.matchedJobTypes || []
    const excludedTerms = job.excluded_terms || job.excludedTerms || []
    const hasMatchInsights =
      matchedRequired.length ||
      matchedPreferred.length ||
      matchedLocations.length ||
      matchedJobTypes.length ||
      excludedTerms.length

    return (
      <Card
        sx={{
          height: '100%',
          display: 'flex',
          flexDirection: 'column',
          borderRadius: 3,
          border: '1px solid rgba(99, 102, 241, 0.25)',
          background: highlight
            ? 'linear-gradient(140deg, rgba(59, 130, 246, 0.28) 0%, rgba(45, 197, 253, 0.18) 50%, rgba(120, 98, 254, 0.28) 100%)'
            : 'linear-gradient(150deg, rgba(15, 23, 42, 0.82) 0%, rgba(27, 36, 56, 0.9) 45%, rgba(20, 38, 62, 0.92) 100%)',
          backdropFilter: 'blur(18px)',
          transition: 'transform 0.25s ease, box-shadow 0.25s ease, border 0.25s ease',
          boxShadow: highlight
            ? '0 24px 48px rgba(56, 189, 248, 0.35)'
            : '0 18px 36px rgba(15, 23, 42, 0.45)',
          '&:hover': {
            transform: 'translateY(-8px)',
            boxShadow: highlight
              ? '0 28px 56px rgba(56, 189, 248, 0.45)'
              : '0 24px 48px rgba(37, 99, 235, 0.35)',
            borderColor: 'rgba(148, 163, 255, 0.65)',
          },
        }}
      >
        <CardContent sx={{ flexGrow: 1 }}>
          <Box display="flex" justifyContent="space-between" alignItems="start" mb={1}>
            <Box flex={1}>
              <Typography variant="h6" fontWeight="bold" gutterBottom noWrap>
                {job.title}
              </Typography>
              <Box display="flex" alignItems="center" gap={1} mb={1}>
                <Business fontSize="small" color="action" />
                <Typography variant="body1" color="textSecondary">
                  {job.company}
                </Typography>
              </Box>
              <Box display="flex" alignItems="center" gap={1} mb={1}>
                <LocationOn fontSize="small" color="action" />
                <Typography variant="body2" color="textSecondary">
                  {job.location || copy.jobCardLocationFallback}
                </Typography>
              </Box>
            </Box>
            {isMatched && job.match_score && (
              <Chip
                label={`${Math.round(job.match_score)}%`}
                color={job.match_score >= 85 ? 'success' : job.match_score >= 70 ? 'warning' : 'default'}
                sx={{ fontWeight: 'bold' }}
              />
            )}
            {!isMatched && highlight && (
              <Chip
                icon={<AutoAwesome fontSize="small" />}
                label={copy.aiMatch}
                color="secondary"
                variant="filled"
                sx={{ fontWeight: 'bold' }}
              />
            )}
          </Box>

          {job.description && (
            <Typography
              variant="body2"
              color="textSecondary"
              sx={{
                mt: 1,
                mb: 2,
                display: '-webkit-box',
                WebkitLineClamp: 3,
                WebkitBoxOrient: 'vertical',
                overflow: 'hidden',
              }}
            >
              {job.description}
            </Typography>
          )}

          <Box display="flex" flexWrap="wrap" gap={1} mt={2}>
            {job.job_type && (
              <Chip
                icon={<Work fontSize="small" />}
                label={job.job_type}
                size="small"
                variant="outlined"
              />
            )}
            {job.source && (
              <Chip
                label={copy.sourceBadge[job.source] || job.source}
                size="small"
                color="primary"
                variant="outlined"
                sx={{ fontWeight: 600 }}
              />
            )}
            {job.salary_min && job.salary_max && (
              <Chip
                icon={<AttachMoney fontSize="small" />}
                label={`${job.salary_min}-${job.salary_max} ${job.salary_currency || 'ILS'}`}
                size="small"
                variant="outlined"
              />
            )}
            <Chip
              label={reviewLabel}
              size="small"
              color={reviewChipColor}
              variant={reviewVariant}
              sx={{ fontWeight: reviewVariant === 'filled' ? 600 : 400 }}
            />
          </Box>

          {job.required_skills && Array.isArray(job.required_skills) && job.required_skills.length > 0 && (
            <Box mt={2}>
              <Typography variant="caption" color="textSecondary" gutterBottom>
                {copy.jobCardSkillsLabel}
              </Typography>
              <Box display="flex" flexWrap="wrap" gap={0.5} mt={0.5}>
                {job.required_skills.slice(0, 5).map((skill, idx) => (
                  <Chip key={idx} label={skill} size="small" />
                ))}
                {job.required_skills.length > 5 && (
                  <Chip label={`+${job.required_skills.length - 5}`} size="small" variant="outlined" />
                )}
              </Box>
            </Box>
          )}

          {job.posted_date && (
            <Box mt={1} display="flex" alignItems="center" gap={0.5}>
              <AccessTime fontSize="small" color="action" />
              <Typography variant="caption" color="textSecondary">
                {`${copy.jobCardDateLabel}: ${new Date(job.posted_date).toLocaleDateString()}`}
              </Typography>
            </Box>
          )}

          {hasMatchInsights ? (
            <Box mt={2}>
              <Typography variant="caption" color="textSecondary" gutterBottom>
                {copy.jobCardMatches?.title || 'Matched keywords'}
              </Typography>
              <Stack direction="row" flexWrap="wrap" gap={0.75}>
                {matchedRequired.map((keyword) => (
                  <Chip
                    key={`required-${job.id}-${keyword}`}
                    label={`${copy.jobCardMatches?.required || 'Required'}: ${keyword}`}
                    size="small"
                    color="primary"
                  />
                ))}
                {matchedPreferred.map((keyword) => (
                  <Chip
                    key={`preferred-${job.id}-${keyword}`}
                    label={`${copy.jobCardMatches?.preferred || 'Preferred'}: ${keyword}`}
                    size="small"
                    color="secondary"
                    variant="outlined"
                  />
                ))}
                {matchedLocations.map((keyword) => (
                  <Chip
                    key={`location-${job.id}-${keyword}`}
                    label={`${copy.jobCardMatches?.locations || 'Location'}: ${keyword}`}
                    size="small"
                    sx={{ bgcolor: 'rgba(59,130,246,0.18)', color: '#dbeafe' }}
                  />
                ))}
                {matchedJobTypes.map((keyword) => (
                  <Chip
                    key={`jobtype-${job.id}-${keyword}`}
                    label={`${copy.jobCardMatches?.jobTypes || 'Job type'}: ${keyword}`}
                    size="small"
                    sx={{ bgcolor: 'rgba(16,185,129,0.18)', color: '#bbf7d0' }}
                  />
                ))}
                {excludedTerms.map((keyword) => (
                  <Chip
                    key={`excluded-${job.id}-${keyword}`}
                    label={`${copy.jobCardMatches?.excluded || 'Excluded'}: ${keyword}`}
                    size="small"
                    color="error"
                    variant="outlined"
                  />
                ))}
              </Stack>
            </Box>
          ) : null}
        </CardContent>
        <CardActions sx={{ p: 2, pt: 0, flexWrap: 'wrap', gap: 1 }}>
          <Button
            size="small"
            variant="contained"
            startIcon={<TaskAlt />}
            onClick={() => handleApplicationAction(job, 'save')}
            disabled={applicationMutation.isLoading && applicationAction === 'save'}
            sx={{ textTransform: 'none' }}
          >
            {copy.jobCardSave}
          </Button>
          <Button
            size="small"
            variant="outlined"
            onClick={() => handleApplicationAction(job, 'apply')}
            disabled={applicationMutation.isLoading && applicationAction === 'apply'}
            sx={{ textTransform: 'none' }}
          >
            {copy.jobCardTrack}
          </Button>
          <Button
            size="small"
            variant="outlined"
            onClick={() => {
              setSelectedJob(job)
              setDialogOpen(true)
            }}
            sx={{ textTransform: 'none' }}
          >
            {copy.jobCardDetails}
          </Button>
          {job.application_url && (
            <Tooltip title={copy.jobCardOpenOriginal}>
              <IconButton
                size="small"
                href={job.application_url}
                target="_blank"
                rel="noopener"
                color="primary"
              >
                <OpenInNew fontSize="small" />
              </IconButton>
            </Tooltip>
          )}
          <Box sx={{ flexGrow: 1 }} />
          <Button
            size="small"
            variant="contained"
            color="success"
            startIcon={<CheckCircle fontSize="small" />}
            onClick={() => handleReviewAction(job, 'approve')}
            disabled={isReviewing}
            sx={{ textTransform: 'none' }}
          >
            {copy.reviewActions.approve}
          </Button>
          <Button
            size="small"
            variant="outlined"
            color="warning"
            startIcon={<Block fontSize="small" />}
            onClick={() => handleReviewAction(job, 'skip')}
            disabled={isReviewing}
            sx={{ textTransform: 'none' }}
          >
            {copy.reviewActions.skip}
          </Button>
          {showResetReview && (
            <Button
              size="small"
              variant="outlined"
              color="info"
              startIcon={<Undo fontSize="small" />}
              onClick={() => handleReviewAction(job, 'reset')}
              disabled={isReviewing}
              sx={{ textTransform: 'none' }}
            >
              {copy.reviewActions.reset}
            </Button>
          )}
        </CardActions>
      </Card>
    )
  }

  return (
    <>
      <Navigation />
      <Box
        sx={{
          minHeight: '100vh',
          py: 6,
          pt: 12,
          background: 'radial-gradient(circle at 20% 20%, rgba(56, 189, 248, 0.18), transparent 55%), radial-gradient(circle at 80% 0%, rgba(99, 102, 241, 0.18), transparent 45%), linear-gradient(180deg, rgba(15, 23, 42, 0.95) 0%, rgba(15, 23, 42, 0.8) 100%)',
          direction: isHebrew ? 'rtl' : 'ltr',
        }}
      >
        <Container maxWidth="xl">
          {/* Hero */}
          <Box mb={5}>
            <Paper
              elevation={0}
              sx={{
                position: 'relative',
                overflow: 'hidden',
                borderRadius: 4,
                p: { xs: 4, md: 6 },
                border: '1px solid rgba(148, 163, 255, 0.25)',
                background: 'linear-gradient(135deg, rgba(99, 102, 241, 0.18) 0%, rgba(56, 189, 248, 0.12) 45%, rgba(14, 165, 233, 0.18) 100%)',
                backdropFilter: 'blur(18px)',
              }}
            >
              <Box
                sx={{
                  position: 'absolute',
                  inset: 0,
                  opacity: 0.35,
                  background: 'radial-gradient(circle at 25% 25%, rgba(255, 255, 255, 0.18), transparent 40%)',
                }}
              />
              <Stack spacing={3} position="relative" zIndex={1}>
                <Stack direction="row" spacing={1} alignItems="center">
                  <AutoAwesome color="primary" />
                  <Typography variant="overline" sx={{ letterSpacing: 2, color: 'rgba(226, 232, 240, 0.9)' }}>
                    {copy.heroEyebrow}
                  </Typography>
                </Stack>
                <Typography
                  variant="h4"
                  component="h1"
                  sx={{ fontWeight: 700, color: '#f8fafc', maxWidth: '720px' }}
                >
                  {copy.heroTitle}
                </Typography>
                <Typography variant="body1" sx={{ color: 'rgba(226, 232, 240, 0.85)', maxWidth: '720px' }}>
                  {copy.heroSubtitle}
                </Typography>
                <Box>
                  <Typography variant="body2" sx={{ color: 'rgba(226, 232, 240, 0.75)', mb: 1 }}>
                    {copy.reviewStatsTitle}
                  </Typography>
                  <Stack direction={{ xs: 'column', sm: 'row' }} spacing={1.5}>
                    <Chip
                      label={`${copy.reviewStatsPending}: ${reviewStats.pending}`}
                      color="warning"
                      variant="outlined"
                      sx={{ fontWeight: 600 }}
                    />
                    <Chip
                      label={`${copy.reviewStatsApproved}: ${reviewStats.approved}`}
                      color="success"
                      variant="outlined"
                      sx={{ fontWeight: 600 }}
                    />
                    <Chip
                      label={`${copy.reviewStatsSkipped}: ${reviewStats.skipped}`}
                      color="default"
                      variant="outlined"
                      sx={{ fontWeight: 600 }}
                    />
                    <Chip
                      label={`${copy.allJobsChip.replace('{{count}}', reviewStats.total)}`}
                      color="primary"
                      variant="filled"
                      sx={{ fontWeight: 600 }}
                    />
                  </Stack>
                </Box>
                <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2}>
                  <Button
                    variant="contained"
                    color="secondary"
                    size="large"
                    startIcon={<CloudSync />}
                    onClick={() => setResumeDialogOpen(true)}
                    sx={{
                      textTransform: 'none',
                      fontWeight: 600,
                      boxShadow: '0 18px 40px rgba(99, 102, 241, 0.35)',
                    }}
                  >
                    {copy.primaryAction}
                  </Button>
                  <Button
                    variant="outlined"
                    size="large"
                    startIcon={<Search />}
                    onClick={() => setScrapeDialogOpen(true)}
                    sx={{ textTransform: 'none', color: '#e0e7ff', borderColor: 'rgba(148, 163, 255, 0.5)' }}
                  >
                    {copy.secondaryAction}
                  </Button>
                  <Button
                    variant="text"
                    size="large"
                    startIcon={<Refresh />}
                    onClick={() => {
                      refetch()
                    refetchMatched()
                    }}
                    sx={{ textTransform: 'none', color: 'rgba(226, 232, 240, 0.85)' }}
                  >
                    {copy.refreshAction}
                  </Button>
                </Stack>
                <Stack
                  direction={{ xs: 'column', sm: 'row' }}
                  spacing={2}
                  alignItems={{ xs: 'flex-start', sm: 'center' }}
                >
                  <Chip
                    icon={<TaskAlt />}
                    label={formatText(copy.dashboardChip, uniqueSystemJobs.length)}
                    color="primary"
                    sx={{ bgcolor: 'rgba(59, 130, 246, 0.15)', color: '#e0f2fe', fontWeight: 500 }}
                  />
                  {liveResults ? (
                    <Chip
                      icon={<Public />}
                      label={formatText(
                        copy.liveChip,
                        liveResults.metadata?.jobs_collected ??
                          liveResults.total ??
                          (liveResults.items?.length || 0)
                      )}
                      color="secondary"
                      sx={{ bgcolor: 'rgba(236, 72, 153, 0.15)', color: '#fce7f3', fontWeight: 500 }}
                    />
                  ) : null}
                  <Chip
                    icon={<Work />}
                    label={copy.trackingChip}
                    sx={{ bgcolor: 'rgba(94, 234, 212, 0.15)', color: '#ccfbf1', fontWeight: 500 }}
                  />
                </Stack>
              </Stack>
              {(isLoading || matchedLoading || resumeSearchMutation.isLoading || isStreaming) && (
                <LinearProgress
                  color="secondary"
                  sx={{
                    mt: 4,
                    height: 6,
                    borderRadius: 3,
                    backgroundColor: 'rgba(255,255,255,0.1)',
                  }}
                />
              )}
            </Paper>
          </Box>

          {resumeSearchError && (
            <Alert severity="warning" sx={{ mb: 4 }}>
              {resumeSearchError}
            </Alert>
          )}

          {/* Search and Filters */}
          <Paper
            elevation={0}
            sx={{
              p: 3,
              mb: 4,
              borderRadius: 3,
              border: '1px solid rgba(148, 163, 255, 0.2)',
              background: 'linear-gradient(135deg, rgba(15, 23, 42, 0.85) 0%, rgba(30, 41, 59, 0.78) 100%)',
              backdropFilter: 'blur(14px)',
            }}
          >
            <Grid container spacing={2}>
              <Grid item xs={12} md={3}>
                <TextField
                  fullWidth
                  placeholder="Search jobs, companies..."
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  onKeyPress={handleSearch}
                  InputProps={{
                    startAdornment: (
                      <InputAdornment position="start">
                        <Search />
                      </InputAdornment>
                    ),
                  }}
                />
              </Grid>
              <Grid item xs={12} md={3}>
                <TextField
                  fullWidth
                  label={copy.filterLocationLabel}
                  value={filters.location}
                  disabled
                  helperText={copy.filterLocationHelper}
                  InputProps={{
                    startAdornment: (
                      <InputAdornment position="start">
                        <LocationOn />
                      </InputAdornment>
                    ),
                    readOnly: true,
                  }}
                />
              </Grid>
              <Grid item xs={12} md={2}>
                <FormControl fullWidth>
                  <InputLabel>Job Type</InputLabel>
                  <Select
                    value={filters.job_type}
                    label="Job Type"
                    onChange={(e) => setFilters({ ...filters, job_type: e.target.value })}
                  >
                    <MenuItem value="">All</MenuItem>
                    <MenuItem value="full-time">Full-time</MenuItem>
                    <MenuItem value="part-time">Part-time</MenuItem>
                    <MenuItem value="contract">Contract</MenuItem>
                    <MenuItem value="freelance">Freelance</MenuItem>
                  </Select>
                </FormControl>
              </Grid>
              <Grid item xs={12} md={2}>
                <FormControl fullWidth>
                  <InputLabel>Source</InputLabel>
                  <Select
                    value={filters.source}
                    label="Source"
                    onChange={(e) => setFilters({ ...filters, source: e.target.value })}
                  >
                    <MenuItem value="">All Sources</MenuItem>
                    <MenuItem value="alljobs">AllJobs</MenuItem>
                    <MenuItem value="jobmaster">JobMaster</MenuItem>
                    <MenuItem value="linkedin">LinkedIn</MenuItem>
                    <MenuItem value="glassdoor">Glassdoor</MenuItem>
                    <MenuItem value="remotive">Remotive</MenuItem>
                    <MenuItem value="arbeitnow">Arbeitnow</MenuItem>
                    <MenuItem value="remoteok">RemoteOK</MenuItem>
                    <MenuItem value="themuse">The Muse</MenuItem>
                    <MenuItem value="medulla">Medulla</MenuItem>
                    <MenuItem value="startup_israel">Startup Israel</MenuItem>
                  </Select>
                </FormControl>
              </Grid>
              <Grid item xs={12} md={2}>
                <FormControl fullWidth>
                  <InputLabel>{copy.filterReviewStatus}</InputLabel>
                  <Select
                    value={filters.review_status}
                    label={copy.filterReviewStatus}
                    onChange={(e) => setFilters({ ...filters, review_status: e.target.value })}
                  >
                    <MenuItem value="">{copy.filterReviewStatusAll}</MenuItem>
                    <MenuItem value="pending">{copy.reviewStatus.pending}</MenuItem>
                    <MenuItem value="approved">{copy.reviewStatus.approved}</MenuItem>
                    <MenuItem value="skipped">{copy.reviewStatus.skipped}</MenuItem>
                  </Select>
                </FormControl>
              </Grid>
            </Grid>
            <Box mt={2} display="flex" gap={1}>
              {(
                (filters.location && filters.location !== 'Israel') ||
                filters.job_type ||
                filters.source ||
                filters.review_status ||
                searchQuery
              ) && (
                <Button
                  size="small"
                  onClick={() => {
                    setFilters({ location: 'Israel', job_type: '', company: '', source: '', review_status: '' })
                    setSearchQuery('')
                    setPage(1)
                  }}
                >
                  {copy.clearFilters}
                </Button>
              )}
            </Box>
          </Paper>

          <Paper
            elevation={0}
            sx={{
              p: 4,
              mb: 4,
              borderRadius: 3,
              border: '1px solid rgba(59, 130, 246, 0.25)',
              background: 'linear-gradient(135deg, rgba(37, 99, 235, 0.18) 0%, rgba(13, 148, 136, 0.15) 100%)',
              backdropFilter: 'blur(16px)',
            }}
          >
            <Stack spacing={2}>
              <Typography variant="h5" fontWeight={700} color="#e0f2fe">
                {copy.liveSourcesTitle}
              </Typography>
              <Typography variant="body2" sx={{ color: 'rgba(226, 232, 240, 0.85)', maxWidth: 680 }}>
                {copy.liveSourcesSubtitle}
              </Typography>
              <Grid container spacing={2}>
                {sourcesList.map((source) => (
                  <Grid item xs={12} sm={6} key={source.id}>
                    <Paper
                      elevation={0}
                      sx={{
                        p: 2.5,
                        borderRadius: 2,
                        background: 'linear-gradient(145deg, rgba(15, 23, 42, 0.7) 0%, rgba(30, 41, 59, 0.85) 100%)',
                        border: '1px solid rgba(148, 163, 255, 0.15)',
                      }}
                    >
                      <Typography variant="subtitle1" fontWeight={600} sx={{ color: '#bae6fd' }}>
                        {source.name}
                      </Typography>
                      <Typography variant="body2" sx={{ color: 'rgba(226, 232, 240, 0.8)', mt: 1 }}>
                        {source.description}
                      </Typography>
                    </Paper>
                  </Grid>
                ))}
              </Grid>
            </Stack>
          </Paper>

          {liveResults && (
            <Paper
              elevation={0}
              sx={{
                p: 4,
                mb: 4,
                borderRadius: 3,
                border: '1px solid rgba(34, 197, 94, 0.35)',
                background: 'linear-gradient(135deg, rgba(34, 197, 94, 0.16) 0%, rgba(15, 118, 110, 0.22) 100%)',
                backdropFilter: 'blur(16px)',
              }}
            >
              {(() => {
                const liveItems = liveResults.items || []
                const liveCount = liveResults.metadata?.jobs_collected ?? liveItems.length
                const formattedSources = (liveResults.metadata?.sources || []).map(
                  (source) => copy.sourceBadge[source] || source.toUpperCase()
                )

                return (
                  <>
                    <Stack
                      direction={{ xs: 'column', md: 'row' }}
                      justifyContent="space-between"
                      alignItems={{ xs: 'flex-start', md: 'center' }}
                      spacing={2}
                      mb={3}
                    >
                      <Box>
                        <Typography variant="h5" fontWeight={700} color="#ecfdf5">
                          {copy.liveResultsTitle}
                        </Typography>
                        <Typography variant="body2" color="rgba(226, 232, 240, 0.9)">
                          {liveResults.metadata?.search_query
                            ? formatText(copy.liveQueryLabel, liveResults.metadata.search_query)
                            : copy.liveFallback}
                        </Typography>
                      </Box>
                      <Stack direction={{ xs: 'column', sm: 'row' }} spacing={1.5}>
                        <Chip
                          label={formatText(copy.liveChip, liveCount)}
                          color="success"
                          sx={{ bgcolor: 'rgba(134, 239, 172, 0.2)', color: '#dcfce7', fontWeight: 600 }}
                        />
                        <Chip
                          icon={<Public fontSize="small" />}
                          label={
                            formattedSources.length
                              ? formattedSources.join(' · ')
                              : isHebrew
                              ? 'מקורות חיצוניים'
                              : 'External sources'
                          }
                          sx={{ bgcolor: 'rgba(45, 212, 191, 0.25)', color: '#ccfbf1', fontWeight: 600 }}
                        />
                      </Stack>
                    </Stack>

                    {Object.keys(liveSearchStatus).length > 0 && (
                      <Stack spacing={1.5} mb={3}>
                        <Stack direction="row" flexWrap="wrap" gap={1}>
                          {Object.entries(liveSearchStatus).map(([source, status]) => {
                            const statusLabel =
                              copy.streamingStatuses[status] || copy.streamingStatuses.running || status
                            const chipColor =
                              status === 'completed'
                                ? 'success'
                                : status === 'failed'
                                ? 'error'
                                : status === 'cancelled'
                                ? 'default'
                                : 'info'
                            return (
                              <Chip
                                key={`status-${source}`}
                                label={`${copy.sourceBadge[source] || source.toUpperCase()}: ${statusLabel}`}
                                color={chipColor}
                                variant="outlined"
                                sx={{ borderColor: 'rgba(148, 163, 255, 0.35)', color: '#ecfdf5', fontWeight: 500 }}
                              />
                            )
                          })}
                        </Stack>
                        {isStreaming && (
                          <Button
                            variant="outlined"
                            color="inherit"
                            size="small"
                            startIcon={<Block fontSize="small" />}
                            onClick={stopStreamingSearch}
                            sx={{
                              alignSelf: 'flex-start',
                              borderColor: 'rgba(252, 211, 77, 0.45)',
                              color: '#fef3c7',
                              '&:hover': {
                                borderColor: 'rgba(252, 211, 77, 0.75)',
                                backgroundColor: 'rgba(252, 211, 77, 0.12)',
                              },
                            }}
                          >
                            {copy.stopStreaming}
                          </Button>
                        )}
                      </Stack>
                    )}

                    {liveResults.metadata?.keywords?.length ? (
                      <Stack direction="row" flexWrap="wrap" gap={1} mb={3}>
                        {liveResults.metadata.keywords.slice(0, 8).map((keyword, idx) => (
                          <Chip
                            key={`${keyword}-${idx}`}
                            label={keyword}
                            size="small"
                            sx={{
                              bgcolor: 'rgba(59, 130, 246, 0.18)',
                              color: '#dbeafe',
                              borderRadius: 2,
                              fontWeight: 500,
                            }}
                          />
                        ))}
                      </Stack>
                    ) : null}

                    {liveItems.length > 0 ? (
                      <Grid container spacing={3}>
                        {liveItems.map((job) => {
                          const key =
                            job.id ||
                            job.source_url ||
                            `${job.source || 'source'}-${job.company || 'company'}-${job.title || 'role'}`
                          return (
                            <Grid item xs={12} sm={6} md={4} lg={3} key={`live-${key}`}>
                              <JobCard job={job} highlight />
                            </Grid>
                          )
                        })}
                      </Grid>
                    ) : (
                      <Alert severity="info" sx={{ bgcolor: 'rgba(15, 118, 110, 0.2)', color: '#f0fdfa' }}>
                        {isStreaming ? copy.streamingPending : copy.liveEmpty}
                      </Alert>
                    )}
                  </>
                )
              })()}
            </Paper>
          )}

          {/* Matched Jobs Section */}
          <Box mb={6}>
            <Paper
              elevation={0}
              sx={{
                p: 4,
                mb: 3,
                borderRadius: 3,
                border: '1px solid rgba(236, 72, 153, 0.35)',
                background: 'linear-gradient(135deg, rgba(236, 72, 153, 0.12) 0%, rgba(59, 130, 246, 0.12) 100%)',
                backdropFilter: 'blur(16px)',
              }}
            >
              <Stack direction={{ xs: 'column', md: 'row' }} justifyContent="space-between" spacing={3}>
                <Box>
                  <Typography variant="h5" fontWeight={700} color="#fdf2f8">
                    {copy.matchedTitle}
                  </Typography>
                  <Typography variant="body2" sx={{ color: 'rgba(255, 228, 230, 0.85)', maxWidth: 640, mt: 1 }}>
                    {copy.matchedSubtitle}
                  </Typography>
                </Box>
                <Stack direction="row" spacing={1.5} alignItems="center">
                  <Chip
                    icon={<AutoAwesome />}
                    label={formatText(copy.matchedChip, matchedJobs.length)}
                    color="secondary"
                    sx={{ bgcolor: 'rgba(236, 72, 153, 0.2)', color: '#fce7f3', fontWeight: 600 }}
                  />
                  <Button
                    variant="outlined"
                    size="small"
                    onClick={() => setResumeDialogOpen(true)}
                    startIcon={<CloudSync />}
                    sx={{ color: '#fce7f3', borderColor: 'rgba(236, 72, 153, 0.35)' }}
                  >
                    {copy.matchedRefresh}
                  </Button>
                </Stack>
              </Stack>
            </Paper>

            {matchedLoading ? (
              <Box display="flex" justifyContent="center" p={4}>
                <CircularProgress color="secondary" />
              </Box>
            ) : matchedError ? (
              <Alert severity="error" sx={{ mb: 4 }}>
                {matchedError.response?.data?.detail || copy.matchedError}
              </Alert>
            ) : matchedJobs.length > 0 ? (
              <>
                <Grid container spacing={3}>
                  {pagedMatchedJobs.map((job) => (
                    <Grid item xs={12} sm={6} md={4} lg={3} key={`matched-${job.id}`}>
                      <JobCard job={job} isMatched highlight />
                    </Grid>
                  ))}
                </Grid>
                {matchedJobs.length > itemsPerPage && (
                  <Box display="flex" justifyContent="center" mt={4}>
                    <Pagination
                      count={Math.ceil(matchedJobs.length / itemsPerPage)}
                      page={matchedPage}
                      onChange={(e, value) => setMatchedPage(value)}
                      color="secondary"
                    />
                  </Box>
                )}
              </>
            ) : (
              <Alert
                severity="info"
                sx={{
                  mb: 4,
                  bgcolor: 'rgba(59, 130, 246, 0.12)',
                  color: '#dbeafe',
                }}
              >
                {copy.matchedEmpty}
              </Alert>
            )}
          </Box>

          {/* All Jobs Section */}
          <Box>
            <Box display="flex" justifyContent="space-between" alignItems="center" mb={3}>
              <Typography variant="h5" fontWeight="bold">
                כל המשרות במערכת
              </Typography>
              {uniqueSystemJobs.length > 0 && (
                <Chip
                  label={`${uniqueSystemJobs.length} משרות פעילות`}
                  color="primary"
                  variant="outlined"
                />
              )}
            </Box>

            {isLoading ? (
              <Box display="flex" justifyContent="center" p={4}>
                <CircularProgress />
              </Box>
            ) : error ? (
              <Alert severity="error">
                {error.response?.data?.detail || 'לא הצלחנו לטעון את המשרות. נסה לרענן את הדף.'}
              </Alert>
            ) : uniqueSystemJobs.length > 0 ? (
              <>
                <Grid container spacing={3}>
                  {uniqueSystemJobs.map((job) => (
                    <Grid item xs={12} sm={6} md={4} lg={3} key={job.id}>
                      <JobCard job={job} />
                    </Grid>
                  ))}
                </Grid>
                {(jobsData?.total || uniqueSystemJobs.length) > itemsPerPage && (
                  <Box display="flex" justifyContent="center" mt={4}>
                    <Pagination
                      count={Math.ceil((jobsData?.total || uniqueSystemJobs.length) / itemsPerPage)}
                      page={page}
                      onChange={(e, value) => setPage(value)}
                      color="primary"
                    />
                  </Box>
                )}
              </>
            ) : (
              <Alert
                severity="info"
                action={
                  <Button color="inherit" size="small" onClick={() => setScrapeDialogOpen(true)}>
                    {copy.manualSearchButton}
                  </Button>
                }
              >
                {copy.allJobsEmpty}
              </Alert>
            )}
          </Box>
        </Container>
      </Box>

      {/* Job Details Dialog */}
      <Dialog open={dialogOpen} onClose={() => setDialogOpen(false)} maxWidth="md" fullWidth>
        <DialogTitle>
          <Typography variant="h5" fontWeight="bold">{selectedJob?.title}</Typography>
          <Typography variant="body1" color="textSecondary">{selectedJob?.company}</Typography>
        </DialogTitle>
        <DialogContent>
          {selectedJob && (
            <Box>
              <Grid container spacing={2} mb={2}>
                <Grid item xs={6}>
                  <Box display="flex" alignItems="center" gap={1}>
                    <LocationOn fontSize="small" />
                    <Typography variant="body2">{selectedJob.location}</Typography>
                  </Box>
                </Grid>
                <Grid item xs={6}>
                  <Box display="flex" alignItems="center" gap={1}>
                    <Work fontSize="small" />
                    <Typography variant="body2">{selectedJob.job_type || 'N/A'}</Typography>
                  </Box>
                </Grid>
                {selectedJob.salary_min && selectedJob.salary_max && (
                  <Grid item xs={6}>
                    <Box display="flex" alignItems="center" gap={1}>
                      <AttachMoney fontSize="small" />
                      <Typography variant="body2">
                        {selectedJob.salary_min}-{selectedJob.salary_max} {selectedJob.salary_currency || 'ILS'}
                      </Typography>
                    </Box>
                  </Grid>
                )}
                <Grid item xs={6}>
                  <Chip label={selectedJob.source?.toUpperCase()} size="small" />
                </Grid>
              </Grid>
              <Divider sx={{ my: 2 }} />
              {selectedJob.description && (
                <Box mb={2}>
                  <Typography variant="h6" gutterBottom>Description</Typography>
                  <Typography variant="body2" color="textSecondary" sx={{ whiteSpace: 'pre-wrap' }}>
                    {selectedJob.description}
                  </Typography>
                </Box>
              )}
              {selectedJob.requirements && (
                <Box mb={2}>
                  <Typography variant="h6" gutterBottom>Requirements</Typography>
                  <Typography variant="body2" color="textSecondary" sx={{ whiteSpace: 'pre-wrap' }}>
                    {selectedJob.requirements}
                  </Typography>
                </Box>
              )}
              {selectedJob.required_skills && Array.isArray(selectedJob.required_skills) && selectedJob.required_skills.length > 0 && (
                <Box>
                  <Typography variant="h6" gutterBottom>Required Skills</Typography>
                  <Box display="flex" flexWrap="wrap" gap={1}>
                    {selectedJob.required_skills.map((skill, idx) => (
                      <Chip key={idx} label={skill} />
                    ))}
                  </Box>
                </Box>
              )}
            </Box>
          )}
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setDialogOpen(false)}>Close</Button>
          {selectedJob && (
            <>
              <Button variant="contained" onClick={() => {
                handleApplicationAction(selectedJob.id)
                setDialogOpen(false)
              }}>
                Apply
              </Button>
              {selectedJob.application_url && (
                <Button
                  variant="outlined"
                  href={selectedJob.application_url}
                  target="_blank"
                  endIcon={<OpenInNew />}
                >
                  View Original
                </Button>
              )}
            </>
          )}
        </DialogActions>
      </Dialog>

      {/* Resume-driven Search Dialog */}
      <Dialog
        open={resumeDialogOpen}
        onClose={() => {
          if (!resumeSearchMutation.isLoading) setResumeDialogOpen(false)
        }}
        maxWidth="sm"
        fullWidth
      >
        <DialogTitle>{copy.resumeSearchDialogTitle}</DialogTitle>
        <DialogContent>
          <Stack spacing={3} sx={{ pt: 1 }}>
            <FormControl fullWidth>
              <InputLabel>{copy.resumeSearchSources}</InputLabel>
              <Select
                multiple
                value={resumeSearchForm.sources}
                label={copy.resumeSearchSources}
                onChange={(e) => {
                  const value = typeof e.target.value === 'string' ? e.target.value.split(',') : e.target.value
                  setResumeSearchForm({ ...resumeSearchForm, sources: value })
                }}
                renderValue={(selected) =>
                  selected
                    .map((value) => resumeSourceOptions.find((option) => option.value === value)?.label || value)
                    .join(', ')
                }
              >
                {resumeSourceOptions.map((option) => (
                  <MenuItem key={option.value} value={option.value}>
                    <Checkbox checked={resumeSearchForm.sources.indexOf(option.value) > -1} />
                    <ListItemText primary={option.label} />
                  </MenuItem>
                ))}
              </Select>
              <FormHelperText>
                {isHebrew
                  ? 'המקורות הנתמכים כרגע פתוחים לשימוש ציבורי וחוקי'
                  : 'All supported sources are public endpoints or authenticated service accounts.'}
              </FormHelperText>
            </FormControl>

            <FormControlLabel
              control={
                <Switch
                  checked={resumeSearchForm.include_resume_keywords}
                  onChange={(e) =>
                    setResumeSearchForm({ ...resumeSearchForm, include_resume_keywords: e.target.checked })
                  }
                />
              }
              label={copy.resumeSearchKeywordToggle}
            />

            <TextField
              fullWidth
              label={copy.resumeSearchQuery}
              placeholder={copy.resumeSearchQueryPlaceholder}
              value={resumeSearchForm.search_query}
              onChange={(e) => setResumeSearchForm({ ...resumeSearchForm, search_query: e.target.value })}
            />

            <TextField
              fullWidth
              label={copy.resumeSearchLocation}
              value={resumeSearchForm.location}
              disabled
              placeholder={copy.resumeSearchLocationPlaceholder}
              helperText={copy.resumeSearchLocationHelper}
              InputProps={{
                readOnly: true,
              }}
            />

            <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2}>
              <TextField
                label={copy.resumeSearchMaxKeywordsLabel}
                type="number"
                value={resumeSearchForm.max_keywords}
                onChange={(e) =>
                  setResumeSearchForm({ ...resumeSearchForm, max_keywords: Number(e.target.value || 1) })
                }
                InputProps={{ inputProps: { min: 1, max: 15 } }}
                fullWidth
              />
              <TextField
                label={copy.resumeSearchPerSourceLabel}
                type="number"
                value={resumeSearchForm.per_source_limit}
                onChange={(e) =>
                  setResumeSearchForm({ ...resumeSearchForm, per_source_limit: Number(e.target.value || 1) })
                }
                InputProps={{ inputProps: { min: 5, max: 100 } }}
                fullWidth
              />
            </Stack>
          </Stack>
        </DialogContent>
        <DialogActions>
          <Button
            onClick={() => setResumeDialogOpen(false)}
            disabled={resumeSearchMutation.isLoading || isStreaming}
          >
            ביטול
          </Button>
          <Button
            onClick={() => handleResumeSearch(true)}
            disabled={isStreaming || resumeSearchMutation.isLoading}
            startIcon={<CloudSync />}
            color="secondary"
          >
            {isStreaming ? copy.resumeSearchLiveLoading : copy.resumeSearchLive}
          </Button>
          <Button
            variant="contained"
            onClick={() => handleResumeSearch(false)}
            disabled={resumeSearchMutation.isLoading || isStreaming}
            startIcon={<TaskAlt />}
          >
            {resumeSearchMutation.isLoading ? copy.resumeSearchQuickLoading : copy.resumeSearchQuick}
          </Button>
        </DialogActions>
      </Dialog>

      {/* Scrape Jobs Dialog */}
      <Dialog open={scrapeDialogOpen} onClose={() => setScrapeDialogOpen(false)} maxWidth="sm" fullWidth>
        <DialogTitle>{copy.manualSearchTitle}</DialogTitle>
        <DialogContent>
          <Box sx={{ pt: 2 }}>
            <TextField
              fullWidth
              label={copy.manualSearchQuery}
              placeholder={copy.manualSearchQueryPlaceholder}
              value={scrapeForm.search_query}
              onChange={(e) => setScrapeForm({ ...scrapeForm, search_query: e.target.value })}
              sx={{ mb: 2 }}
            />
            <TextField
              fullWidth
              label={copy.manualSearchLocation}
              value={scrapeForm.location}
              disabled
              helperText={copy.manualSearchLocationHelper}
              InputProps={{
                readOnly: true,
              }}
              sx={{ mb: 2 }}
            />
            <FormControl fullWidth>
              <InputLabel>{copy.resumeSearchSources}</InputLabel>
              <Select
                value={scrapeForm.source}
                label={copy.resumeSearchSources}
                onChange={(e) => setScrapeForm({ ...scrapeForm, source: e.target.value })}
              >
                <MenuItem value="alljobs">AllJobs</MenuItem>
                <MenuItem value="jobmaster">JobMaster</MenuItem>
                <MenuItem value="linkedin">LinkedIn</MenuItem>
                <MenuItem value="remotive">Remotive</MenuItem>
                <MenuItem value="arbeitnow">Arbeitnow</MenuItem>
                <MenuItem value="remoteok">RemoteOK</MenuItem>
                <MenuItem value="themuse">The Muse</MenuItem>
                <MenuItem value="medulla">Medulla</MenuItem>
                <MenuItem value="startup_israel">Startup Israel</MenuItem>
                <MenuItem value="all">כל המקורות</MenuItem>
              </Select>
            </FormControl>
          </Box>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setScrapeDialogOpen(false)}>{copy.manualSearchCancel}</Button>
          <Button
            variant="contained"
            onClick={handleScrape}
            disabled={scrapeMutation.isLoading}
          >
            {scrapeMutation.isLoading ? copy.manualSearchLoading : copy.manualSearchButton}
          </Button>
        </DialogActions>
      </Dialog>
    </>
  )
}

export default Jobs
