import React from 'react'
import {
  Container,
  Paper,
  Typography,
  Box,
  Card,
  CardContent,
  AppBar,
  Toolbar,
  Button,
  Chip,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Alert,
  LinearProgress,
} from '@mui/material'
import {
  Search,
  CheckCircle,
  Error,
  HourglassEmpty,
  Cancel,
} from '@mui/icons-material'
import { useNavigate } from 'react-router-dom'
import { useAuth } from '../contexts/AuthContext'
import { useQuery } from 'react-query'
import api from '../services/api'

const JobSearchHistory = () => {
  const { user, logout } = useAuth()
  const navigate = useNavigate()

  const { data: searches, isLoading, refetch } = useQuery('jobSearchHistory', async () => {
    try {
      const response = await api.get('/jobs/search-history')
      return response.data
    } catch {
      return []
    }
  })

  const getStatusIcon = (status) => {
    switch (status) {
      case 'completed':
        return <CheckCircle color="success" />
      case 'failed':
        return <Error color="error" />
      case 'running':
        return <HourglassEmpty color="warning" />
      case 'pending':
        return <HourglassEmpty color="info" />
      default:
        return <Cancel color="disabled" />
    }
  }

  const getStatusColor = (status) => {
    switch (status) {
      case 'completed':
        return 'success'
      case 'failed':
        return 'error'
      case 'running':
        return 'warning'
      case 'pending':
        return 'info'
      default:
        return 'default'
    }
  }

  return (
    <>
      <AppBar position="static">
        <Toolbar>
          <Typography variant="h6" component="div" sx={{ flexGrow: 1 }}>
            Job Hunter AI
          </Typography>
          <Button color="inherit" onClick={() => navigate('/dashboard')}>
            Dashboard
          </Button>
          <Button color="inherit" onClick={() => navigate('/jobs')}>
            Jobs
          </Button>
          <Button color="inherit" onClick={() => navigate('/applications')}>
            Applications
          </Button>
          <Button color="inherit" onClick={() => navigate('/resume')}>
            Resume
          </Button>
          <Button color="inherit" onClick={() => navigate('/chat')}>
            AI Assistant
          </Button>
          <Button color="inherit" onClick={logout}>
            Logout
          </Button>
        </Toolbar>
      </AppBar>

      <Box sx={{ bgcolor: 'background.default', minHeight: '100vh', py: 4 }}>
        <Container maxWidth="lg">
          <Box mb={4} display="flex" justifyContent="space-between" alignItems="center">
            <Box>
              <Typography variant="h4" component="h1" gutterBottom fontWeight="bold">
                Job Search History 📊
              </Typography>
              <Typography variant="body1" color="textSecondary">
                Track all your job searches and scraping activities
              </Typography>
            </Box>
            <Button
              variant="contained"
              startIcon={<Search />}
              onClick={() => navigate('/jobs')}
            >
              New Search
            </Button>
          </Box>

          {isLoading ? (
            <LinearProgress />
          ) : !searches || searches.length === 0 ? (
            <Alert severity="info">
              No search history found. Start a job search to see it here.
            </Alert>
          ) : (
            <TableContainer component={Paper}>
              <Table>
                <TableHead>
                  <TableRow>
                    <TableCell><strong>Search Query</strong></TableCell>
                    <TableCell><strong>Location</strong></TableCell>
                    <TableCell><strong>Source</strong></TableCell>
                    <TableCell><strong>Status</strong></TableCell>
                    <TableCell><strong>Jobs Found</strong></TableCell>
                    <TableCell><strong>Jobs Saved</strong></TableCell>
                    <TableCell><strong>Date</strong></TableCell>
                  </TableRow>
                </TableHead>
                <TableBody>
                  {searches.map((search) => (
                    <TableRow key={search.id} hover>
                      <TableCell>
                        <Typography variant="body1" fontWeight="medium">
                          {search.search_query}
                        </Typography>
                      </TableCell>
                      <TableCell>
                        {search.location || 'N/A'}
                      </TableCell>
                      <TableCell>
                        <Chip
                          label={search.source.toUpperCase()}
                          size="small"
                          color="primary"
                          variant="outlined"
                        />
                      </TableCell>
                      <TableCell>
                        <Box display="flex" alignItems="center" gap={1}>
                          {getStatusIcon(search.status)}
                          <Chip
                            label={search.status}
                            size="small"
                            color={getStatusColor(search.status)}
                          />
                        </Box>
                      </TableCell>
                      <TableCell>
                        <Typography variant="body1" fontWeight="bold">
                          {search.jobs_found}
                        </Typography>
                      </TableCell>
                      <TableCell>
                        <Typography variant="body1" fontWeight="bold" color="success.main">
                          {search.jobs_saved}
                        </Typography>
                      </TableCell>
                      <TableCell>
                        <Typography variant="body2" color="textSecondary">
                          {new Date(search.created_at).toLocaleString()}
                        </Typography>
                        {search.completed_at && (
                          <Typography variant="caption" color="textSecondary" display="block">
                            Completed: {new Date(search.completed_at).toLocaleString()}
                          </Typography>
                        )}
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </TableContainer>
          )}

          {/* Statistics Summary */}
          {searches && searches.length > 0 && (
            <Grid container spacing={3} sx={{ mt: 3 }}>
              <Grid item xs={12} md={4}>
                <Card>
                  <CardContent>
                    <Typography variant="h6" gutterBottom>
                      Total Searches
                    </Typography>
                    <Typography variant="h3" color="primary">
                      {searches.length}
                    </Typography>
                  </CardContent>
                </Card>
              </Grid>
              <Grid item xs={12} md={4}>
                <Card>
                  <CardContent>
                    <Typography variant="h6" gutterBottom>
                      Total Jobs Found
                    </Typography>
                    <Typography variant="h3" color="success.main">
                      {searches.reduce((sum, s) => sum + (s.jobs_found || 0), 0)}
                    </Typography>
                  </CardContent>
                </Card>
              </Grid>
              <Grid item xs={12} md={4}>
                <Card>
                  <CardContent>
                    <Typography variant="h6" gutterBottom>
                      Total Jobs Saved
                    </Typography>
                    <Typography variant="h3" color="info.main">
                      {searches.reduce((sum, s) => sum + (s.jobs_saved || 0), 0)}
                    </Typography>
                  </CardContent>
                </Card>
              </Grid>
            </Grid>
          )}

          <Box mt={3}>
            <Button
              variant="outlined"
              onClick={() => navigate('/dashboard')}
            >
              Back to Dashboard
            </Button>
          </Box>
        </Container>
      </Box>
    </>
  )
}

export default JobSearchHistory

