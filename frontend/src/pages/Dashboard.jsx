import React from 'react'
import {
  Container,
  Typography,
  Box,
  Grid,
  Card,
  CardContent,
  Button,
  LinearProgress,
  Chip,
  Avatar,
  Divider,
} from '@mui/material'
import {
  WorkOutline,
  PendingActions,
  PersonSearch,
  TrendingUp,
  UploadFile,
  Article,
  ChatBubbleOutline,
  Code,
  Search,
} from '@mui/icons-material'
import { useNavigate } from 'react-router-dom'
import { useAuth } from '../contexts/AuthContext'
import { useQuery } from 'react-query'
import api from '../services/api'
import Navigation from '../components/Navigation'

const Dashboard = () => {
  const { user, logout } = useAuth()
  const navigate = useNavigate()

  const { data: applications, isLoading: appsLoading } = useQuery('applications', async () => {
    try {
      const response = await api.get('/applications/')
      return response.data
    } catch {
      return []
    }
  })

  const { data: matchedJobs, isLoading: jobsLoading } = useQuery('matchedJobs', async () => {
    try {
      const response = await api.get('/jobs/matched')
      return response.data
    } catch {
      return { total: 0, items: [] }
    }
  })

  const { data: resumes } = useQuery('resumes', async () => {
    try {
      const response = await api.get('/resumes/')
      return response.data
    } catch {
      return []
    }
  })

  const stats = {
    totalApplications: applications?.length || 0,
    pending: applications?.filter(app => app.status === 'pending').length || 0,
    interviews: applications?.filter(app => app.status === 'interview').length || 0,
    accepted: applications?.filter(app => app.status === 'accepted').length || 0,
    rejected: applications?.filter(app => app.status === 'rejected').length || 0,
    matchedJobs: matchedJobs?.total || 0,
    resumesCount: resumes?.length || 0,
    activeResume: resumes?.find(r => r.is_active === 1) || null,
  }

  const StatCard = ({ title, value, icon: Icon, color, onClick }) => (
    <Card
      sx={{
        height: '100%',
        cursor: onClick ? 'pointer' : 'default',
        transition: 'transform 0.2s, box-shadow 0.2s',
        '&:hover': onClick ? {
          transform: 'translateY(-4px)',
          boxShadow: 4,
        } : {},
      }}
      onClick={onClick}
    >
      <CardContent>
        <Box display="flex" justifyContent="space-between" alignItems="center">
          <Box>
            <Typography color="textSecondary" gutterBottom variant="body2" fontWeight="medium">
              {title}
            </Typography>
            <Typography variant="h4" component="div" fontWeight="bold" color={color || 'primary'}>
              {value}
            </Typography>
          </Box>
          <Avatar
            sx={{
              bgcolor: `${color || 'primary'}.light`,
              width: 56,
              height: 56,
            }}
          >
            <Icon sx={{ fontSize: 32, color: `${color || 'primary'}.main` }} />
          </Avatar>
        </Box>
      </CardContent>
    </Card>
  )

  const QuickActionCard = ({ title, description, icon: Icon, color, onClick }) => (
    <Card
      sx={{
        height: '100%',
        cursor: 'pointer',
        transition: 'transform 0.2s, box-shadow 0.2s',
        '&:hover': {
          transform: 'translateY(-4px)',
          boxShadow: 4,
        },
      }}
      onClick={onClick}
    >
      <CardContent>
        <Box display="flex" alignItems="center" mb={2}>
          <Avatar sx={{ bgcolor: `${color}.light`, mr: 2 }}>
            <Icon sx={{ color: `${color}.main` }} />
          </Avatar>
          <Typography variant="h6" fontWeight="bold">
            {title}
          </Typography>
        </Box>
        <Typography variant="body2" color="textSecondary">
          {description}
        </Typography>
      </CardContent>
    </Card>
  )

  return (
    <>
      <Navigation />
      <Box sx={{ bgcolor: 'background.default', minHeight: '100vh', pb: 4, pt: 10 }}>
        <Container maxWidth="xl">
          {/* Welcome Section */}
          <Box mb={4}>
            <Typography variant="h3" component="h1" gutterBottom fontWeight="bold">
              Welcome back, {user?.full_name || user?.email?.split('@')[0]}! 👋
            </Typography>
            <Typography variant="body1" color="textSecondary">
              Here's your job hunting overview
            </Typography>
          </Box>

          {/* Stats Grid */}
          <Grid container spacing={3} sx={{ mb: 4 }}>
            <Grid item xs={12} sm={6} md={3}>
              <StatCard
                title="Total Applications"
                value={stats.totalApplications}
                icon={WorkOutline}
                color="primary"
                onClick={() => navigate('/applications')}
              />
            </Grid>
            <Grid item xs={12} sm={6} md={3}>
              <StatCard
                title="Pending"
                value={stats.pending}
                icon={PendingActions}
                color="warning"
                onClick={() => navigate('/applications')}
              />
            </Grid>
            <Grid item xs={12} sm={6} md={3}>
              <StatCard
                title="Matched Jobs"
                value={stats.matchedJobs}
                icon={PersonSearch}
                color="success"
                onClick={() => navigate('/jobs')}
              />
            </Grid>
            <Grid item xs={12} sm={6} md={3}>
              <StatCard
                title="Interviews"
                value={stats.interviews}
                icon={TrendingUp}
                color="info"
                onClick={() => navigate('/applications')}
              />
            </Grid>
          </Grid>

          {/* Application Status Progress */}
          {stats.totalApplications > 0 && (
            <Card sx={{ mb: 4 }}>
              <CardContent>
                <Typography variant="h6" gutterBottom fontWeight="bold">
                  Application Status
                </Typography>
                <Box sx={{ mt: 2 }}>
                  <Box display="flex" justifyContent="space-between" mb={1}>
                    <Typography variant="body2">Accepted</Typography>
                    <Typography variant="body2" fontWeight="bold">
                      {stats.accepted} ({Math.round((stats.accepted / stats.totalApplications) * 100)}%)
                    </Typography>
                  </Box>
                  <LinearProgress
                    variant="determinate"
                    value={(stats.accepted / stats.totalApplications) * 100}
                    color="success"
                    sx={{ height: 8, borderRadius: 4, mb: 2 }}
                  />
                  <Box display="flex" justifyContent="space-between" mb={1}>
                    <Typography variant="body2">Pending</Typography>
                    <Typography variant="body2" fontWeight="bold">
                      {stats.pending} ({Math.round((stats.pending / stats.totalApplications) * 100)}%)
                    </Typography>
                  </Box>
                  <LinearProgress
                    variant="determinate"
                    value={(stats.pending / stats.totalApplications) * 100}
                    color="warning"
                    sx={{ height: 8, borderRadius: 4, mb: 2 }}
                  />
                  <Box display="flex" justifyContent="space-between" mb={1}>
                    <Typography variant="body2">Rejected</Typography>
                    <Typography variant="body2" fontWeight="bold">
                      {stats.rejected} ({Math.round((stats.rejected / stats.totalApplications) * 100)}%)
                    </Typography>
                  </Box>
                  <LinearProgress
                    variant="determinate"
                    value={(stats.rejected / stats.totalApplications) * 100}
                    color="error"
                    sx={{ height: 8, borderRadius: 4 }}
                  />
                </Box>
              </CardContent>
            </Card>
          )}

          {/* Quick Actions */}
          <Typography variant="h5" gutterBottom fontWeight="bold" sx={{ mb: 2 }}>
            Quick Actions
          </Typography>
          <Grid container spacing={3} sx={{ mb: 4 }}>
            <Grid item xs={12} sm={6} md={4}>
              <QuickActionCard
                title="Upload Resume"
                description="Upload and analyze your resume with AI"
                icon={UploadFile}
                color="primary"
                onClick={() => navigate('/resume')}
              />
            </Grid>
            <Grid item xs={12} sm={6} md={4}>
              <QuickActionCard
                title="View Resume Analysis"
                description="See detailed analysis of your resume"
                icon={Article}
                color="info"
                onClick={() => navigate('/resume-analysis')}
              />
            </Grid>
          </Grid>

          <Grid container spacing={3} sx={{ mb: 4 }}>
            <Grid item xs={12} sm={6} md={4}>
              <QuickActionCard
                title="Keywords Analysis"
                description="View extracted keywords from your resume"
                icon={Code}
                color="secondary"
                onClick={() => navigate('/keywords')}
              />
            </Grid>
            <Grid item xs={12} sm={6} md={4}>
              <QuickActionCard
                title="Search History"
                description="View your job search history"
                icon={Search}
                color="warning"
                onClick={() => navigate('/search-history')}
              />
            </Grid>
            <Grid item xs={12} sm={6} md={4}>
              <QuickActionCard
                title="Browse Jobs"
                description="Explore available job opportunities"
                icon={WorkOutline}
                color="primary"
                onClick={() => navigate('/jobs')}
              />
            </Grid>
            <Grid item xs={12} sm={6} md={4}>
              <QuickActionCard
                title="Chat with AI"
                description="Get personalized job hunting advice"
                icon={ChatBubbleOutline}
                color="success"
                onClick={() => navigate('/chat')}
              />
            </Grid>
          </Grid>

          {/* Resume Status */}
          {stats.activeResume ? (
            <Card sx={{ mb: 4 }}>
              <CardContent>
                <Box display="flex" justifyContent="space-between" alignItems="center" mb={2}>
                  <Typography variant="h6" fontWeight="bold">
                    Active Resume
                  </Typography>
                  <Chip label="Active" color="success" size="small" />
                </Box>
                <Typography variant="body1" gutterBottom>
                  {stats.activeResume.filename}
                </Typography>
                {stats.activeResume.skills && Array.isArray(stats.activeResume.skills) && stats.activeResume.skills.length > 0 && (
                  <Box mt={2}>
                    <Typography variant="body2" color="textSecondary" gutterBottom>
                      Skills ({stats.activeResume.skills.length}):
                    </Typography>
                    <Box display="flex" flexWrap="wrap" gap={1}>
                      {stats.activeResume.skills.slice(0, 10).map((skill, idx) => (
                        <Chip key={idx} label={skill} size="small" variant="outlined" />
                      ))}
                      {stats.activeResume.skills.length > 10 && (
                        <Chip label={`+${stats.activeResume.skills.length - 10} more`} size="small" />
                      )}
                    </Box>
                  </Box>
                )}
                <Button
                  variant="outlined"
                  size="small"
                  sx={{ mt: 2 }}
                  onClick={() => navigate('/resume-analysis')}
                >
                  View Full Analysis
                </Button>
              </CardContent>
            </Card>
          ) : (
            <Card sx={{ mb: 4, bgcolor: 'warning.light', opacity: 0.8 }}>
              <CardContent>
                <Typography variant="h6" gutterBottom fontWeight="bold">
                  No Active Resume
                </Typography>
                <Typography variant="body2" color="textSecondary" gutterBottom>
                  Upload your resume to start matching with jobs
                </Typography>
                <Button
                  variant="contained"
                  color="primary"
                  sx={{ mt: 2 }}
                  onClick={() => navigate('/resume')}
                >
                  Upload Resume
                </Button>
              </CardContent>
            </Card>
          )}

          {/* Recent Matched Jobs Preview */}
          {matchedJobs?.items && matchedJobs.items.length > 0 && (
            <Card>
              <CardContent>
                <Box display="flex" justifyContent="space-between" alignItems="center" mb={2}>
                  <Typography variant="h6" fontWeight="bold">
                    Top Matched Jobs
                  </Typography>
                  <Button size="small" onClick={() => navigate('/jobs')}>
                    View All
                  </Button>
                </Box>
                <Grid container spacing={2}>
                  {matchedJobs.items.slice(0, 3).map((job) => (
                    <Grid item xs={12} md={4} key={job.id}>
                      <Card variant="outlined">
                        <CardContent>
                          <Typography variant="h6" gutterBottom noWrap>
                            {job.title}
                          </Typography>
                          <Typography variant="body2" color="textSecondary" gutterBottom>
                            {job.company} • {job.location}
                          </Typography>
                          {job.match_score && (
                            <Box mt={1}>
                              <Chip
                                label={`${job.match_score}% Match`}
                                color={job.match_score >= 85 ? 'success' : job.match_score >= 70 ? 'warning' : 'default'}
                                size="small"
                              />
                            </Box>
                          )}
                        </CardContent>
                      </Card>
                    </Grid>
                  ))}
                </Grid>
              </CardContent>
            </Card>
          )}
        </Container>
      </Box>
    </>
  )
}

export default Dashboard
