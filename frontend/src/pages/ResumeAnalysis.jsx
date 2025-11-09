import React from 'react'
import {
  Container,
  Paper,
  Typography,
  Box,
  Grid,
  Card,
  CardContent,
  Chip,
  List,
  ListItem,
  ListItemText,
  Divider,
  AppBar,
  Toolbar,
  Button,
  LinearProgress,
  Alert,
} from '@mui/material'
import {
  Person,
  Email,
  Phone,
  Code,
  Work,
  School,
  Language,
  Description,
  Timeline,
  Insights,
  Star,
} from '@mui/icons-material'
import { useNavigate } from 'react-router-dom'
import { useAuth } from '../contexts/AuthContext'
import { useQuery } from 'react-query'
import api from '../services/api'

const ResumeAnalysis = () => {
  const { user, logout } = useAuth()
  const navigate = useNavigate()

  const { data: resumes, isLoading } = useQuery('resumes', async () => {
    const response = await api.get('/resumes/')
    return response.data
  })

  const activeResume = resumes?.find(r => r.is_active === 1) || resumes?.[0]

  if (isLoading) {
    return (
      <Box sx={{ display: 'flex', justifyContent: 'center', alignItems: 'center', minHeight: '100vh' }}>
        <LinearProgress sx={{ width: '50%' }} />
      </Box>
    )
  }

  if (!activeResume) {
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
            <Button color="inherit" onClick={logout}>
              Logout
            </Button>
          </Toolbar>
        </AppBar>
        <Container maxWidth="md" sx={{ mt: 4 }}>
          <Alert severity="info">
            No resume found. Please upload a resume first.
          </Alert>
          <Button
            variant="contained"
            sx={{ mt: 2 }}
            onClick={() => navigate('/resume')}
          >
            Upload Resume
          </Button>
        </Container>
      </>
    )
  }

  const skills = Array.isArray(activeResume.skills) ? activeResume.skills : []
  const experience = Array.isArray(activeResume.experience) ? activeResume.experience : []
  const education = Array.isArray(activeResume.education) ? activeResume.education : []
  const languages = Array.isArray(activeResume.languages) ? activeResume.languages : []

  const parseISODate = (value) => {
    if (!value) return null
    try {
      return new Date(value)
    } catch {
      return null
    }
  }

  const computeDurationMonths = (exp) => {
    if (typeof exp.duration_months === 'number') return exp.duration_months
    const start = parseISODate(exp.start_date)
    const end = exp.end_date ? parseISODate(exp.end_date) : new Date()
    if (!start || !end || Number.isNaN(start.getTime()) || Number.isNaN(end.getTime())) {
      return 0
    }
    const months = (end.getFullYear() - start.getFullYear()) * 12 + (end.getMonth() - start.getMonth())
    return months >= 0 ? months : 0
  }

  const experienceWithMeta = experience
    .map((exp) => ({
      ...exp,
      duration_months: computeDurationMonths(exp),
      technologies: Array.isArray(exp.technologies) ? exp.technologies : [],
    }))
    .sort((a, b) => {
      const aStart = parseISODate(a.start_date)
      const bStart = parseISODate(b.start_date)
      if (!aStart || !bStart) return 0
      return bStart - aStart
    })

  const totalExperienceMonths = experienceWithMeta.reduce((acc, item) => acc + (item.duration_months || 0), 0)

  const topRoles = Object.entries(
    experienceWithMeta.reduce((acc, item) => {
      const key = (item.title || 'Unknown Role').trim()
      acc[key] = (acc[key] || 0) + (item.duration_months || 0)
      return acc
    }, {}),
  )
    .sort((a, b) => b[1] - a[1])
    .slice(0, 3)
    .map(([title, months]) => ({
      title,
      years: (months / 12).toFixed(1),
    }))

  const techFrequency = experienceWithMeta.reduce((acc, item) => {
    item.technologies.forEach((tech) => {
      acc[tech] = (acc[tech] || 0) + 1
    })
    return acc
  }, {})

  const topTechnologies = Object.entries(techFrequency)
    .sort((a, b) => b[1] - a[1])
    .slice(0, 6)

  const totalExperienceYears = (totalExperienceMonths / 12).toFixed(1)

  const InfoCard = ({ title, value, icon: Icon, color = 'primary' }) => (
    <Card>
      <CardContent>
        <Box display="flex" alignItems="center" mb={1}>
          <Icon sx={{ mr: 1, color: `${color}.main` }} />
          <Typography variant="body2" color="textSecondary" fontWeight="medium">
            {title}
          </Typography>
        </Box>
        <Typography variant="h6" fontWeight="bold">
          {value || 'Not specified'}
        </Typography>
      </CardContent>
    </Card>
  )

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
          <Box mb={4}>
            <Typography variant="h4" component="h1" gutterBottom fontWeight="bold">
              Resume Analysis 📄
            </Typography>
            <Typography variant="body1" color="textSecondary">
              Detailed analysis of your resume: {activeResume.filename}
            </Typography>
          </Box>

          {/* Contact Information */}
          <Card sx={{ mb: 3 }}>
            <CardContent>
              <Typography variant="h6" gutterBottom fontWeight="bold" sx={{ mb: 2 }}>
                Contact Information
              </Typography>
              <Grid container spacing={2}>
                <Grid item xs={12} md={4}>
                  <InfoCard
                    title="Name"
                    value={activeResume.name}
                    icon={Person}
                    color="primary"
                  />
                </Grid>
                <Grid item xs={12} md={4}>
                  <InfoCard
                    title="Email"
                    value={activeResume.email}
                    icon={Email}
                    color="info"
                  />
                </Grid>
                <Grid item xs={12} md={4}>
                  <InfoCard
                    title="Phone"
                    value={activeResume.phone}
                    icon={Phone}
                    color="success"
                  />
                </Grid>
              </Grid>
            </CardContent>
          </Card>

          {/* Summary */}
          <Grid container spacing={3} sx={{ mb: 3 }}>
            <Grid item xs={12} md={4}>
              <Card>
                <CardContent>
                  <Box display="flex" alignItems="center" mb={1}>
                    <Timeline sx={{ mr: 1, color: 'primary.main' }} />
                    <Typography variant="body2" color="textSecondary" fontWeight="medium">
                      Total Experience
                    </Typography>
                  </Box>
                  <Typography variant="h5" fontWeight="bold">
                    {Number.isNaN(Number(totalExperienceYears)) ? '—' : `${totalExperienceYears} years`}
                  </Typography>
                  <Typography variant="body2" color="textSecondary">
                    Across all roles identified in your resume
                  </Typography>
                </CardContent>
              </Card>
            </Grid>
            <Grid item xs={12} md={4}>
              <Card>
                <CardContent>
                  <Box display="flex" alignItems="center" mb={1}>
                    <Insights sx={{ mr: 1, color: 'secondary.main' }} />
                    <Typography variant="body2" color="textSecondary" fontWeight="medium">
                      Core Technologies
                    </Typography>
                  </Box>
                  {topTechnologies.length > 0 ? (
                    <Box display="flex" flexWrap="wrap" gap={1}>
                      {topTechnologies.map(([tech, count]) => (
                        <Chip key={tech} label={`${tech} (${count})`} color="secondary" variant="outlined" />
                      ))}
                    </Box>
                  ) : (
                    <Typography variant="body2" color="textSecondary">
                      No technologies detected
                    </Typography>
                  )}
                </CardContent>
              </Card>
            </Grid>
            <Grid item xs={12} md={4}>
              <Card>
                <CardContent>
                  <Box display="flex" alignItems="center" mb={1}>
                    <Star sx={{ mr: 1, color: 'warning.main' }} />
                    <Typography variant="body2" color="textSecondary" fontWeight="medium">
                      Leading Roles
                    </Typography>
                  </Box>
                  {topRoles.length > 0 ? (
                    topRoles.map((role) => (
                      <Typography key={role.title} variant="body2" color="textPrimary">
                        <strong>{role.title}</strong> · {role.years} years
                      </Typography>
                    ))
                  ) : (
                    <Typography variant="body2" color="textSecondary">
                      No roles detected
                    </Typography>
                  )}
                </CardContent>
              </Card>
            </Grid>
          </Grid>

          {/* Skills */}
          <Card sx={{ mb: 3 }}>
            <CardContent>
              <Box display="flex" alignItems="center" mb={2}>
                <Code sx={{ mr: 1, color: 'primary.main' }} />
                <Typography variant="h6" fontWeight="bold">
                  Skills ({skills.length})
                </Typography>
              </Box>
              {skills.length > 0 ? (
                <Box display="flex" flexWrap="wrap" gap={1}>
                  {skills.map((skill, idx) => (
                    <Chip
                      key={idx}
                      label={skill}
                      color="primary"
                      variant="outlined"
                      sx={{ fontWeight: 'medium' }}
                    />
                  ))}
                </Box>
              ) : (
                <Typography variant="body2" color="textSecondary">
                  No skills extracted from resume
                </Typography>
              )}
            </CardContent>
          </Card>

          {/* Work Experience */}
          <Card sx={{ mb: 3 }}>
            <CardContent>
              <Box display="flex" alignItems="center" mb={2}>
                <Work sx={{ mr: 1, color: 'primary.main' }} />
                <Typography variant="h6" fontWeight="bold">
                  Work Experience ({experience.length})
                </Typography>
              </Box>
              {experience.length > 0 ? (
                <List>
                  {experienceWithMeta.map((exp, idx) => (
                    <React.Fragment key={idx}>
                      <ListItem>
                        <ListItemText
                          primary={exp.title || exp.summary || 'Experience Entry'}
                          secondary={
                            <Box>
                              {exp.company && (
                                <Typography variant="body2" color="textPrimary">
                                  {exp.company}
                                </Typography>
                              )}
                              {(exp.start_date || exp.end_date || exp.duration_human) && (
                                <Typography variant="body2" color="textSecondary">
                                  {(exp.start_date && new Date(exp.start_date).getFullYear()) || '—'} –
                                  {exp.end_date ? new Date(exp.end_date).getFullYear() : 'Present'} ·{' '}
                                  {exp.duration_human || `${exp.duration_months || 0} months`}
                                </Typography>
                              )}
                              {exp.summary && (
                                <Typography variant="body2" color="textSecondary" sx={{ mt: 1 }}>
                                  {exp.summary}
                                </Typography>
                              )}
                              {Array.isArray(exp.technologies) && exp.technologies.length > 0 && (
                                <Box display="flex" flexWrap="wrap" gap={1} sx={{ mt: 1 }}>
                                  {exp.technologies.map((tech) => (
                                    <Chip key={tech} label={tech} size="small" color="primary" variant="outlined" />
                                  ))}
                                </Box>
                              )}
                            </Box>
                          }
                        />
                      </ListItem>
                      {idx < experienceWithMeta.length - 1 && <Divider />}
                    </React.Fragment>
                  ))}
                </List>
              ) : (
                <Typography variant="body2" color="textSecondary">
                  No work experience extracted from resume
                </Typography>
              )}
            </CardContent>
          </Card>

          {/* Education */}
          <Card sx={{ mb: 3 }}>
            <CardContent>
              <Box display="flex" alignItems="center" mb={2}>
                <School sx={{ mr: 1, color: 'primary.main' }} />
                <Typography variant="h6" fontWeight="bold">
                  Education ({education.length})
                </Typography>
              </Box>
              {education.length > 0 ? (
                <List>
                  {education.map((edu, idx) => (
                    <React.Fragment key={idx}>
                      <ListItem>
                        <ListItemText
                          primary={edu.degree || edu.institution || edu.description || 'Education Entry'}
                          secondary={
                            <Box>
                              {edu.institution && <Typography variant="body2">{edu.institution}</Typography>}
                              {edu.year && <Typography variant="body2" color="textSecondary">{edu.year}</Typography>}
                              {edu.description && typeof edu.description === 'string' && (
                                <Typography variant="body2" color="textSecondary" sx={{ mt: 1 }}>
                                  {edu.description}
                                </Typography>
                              )}
                            </Box>
                          }
                        />
                      </ListItem>
                      {idx < education.length - 1 && <Divider />}
                    </React.Fragment>
                  ))}
                </List>
              ) : (
                <Typography variant="body2" color="textSecondary">
                  No education information extracted from resume
                </Typography>
              )}
            </CardContent>
          </Card>

          {/* Languages */}
          <Card sx={{ mb: 3 }}>
            <CardContent>
              <Box display="flex" alignItems="center" mb={2}>
                <Language sx={{ mr: 1, color: 'primary.main' }} />
                <Typography variant="h6" fontWeight="bold">
                  Languages ({languages.length})
                </Typography>
              </Box>
              {languages.length > 0 ? (
                <Box display="flex" flexWrap="wrap" gap={1}>
                  {languages.map((lang, idx) => (
                    <Chip
                      key={idx}
                      label={lang}
                      color="secondary"
                      variant="outlined"
                      sx={{ fontWeight: 'medium' }}
                    />
                  ))}
                </Box>
              ) : (
                <Typography variant="body2" color="textSecondary">
                  No languages extracted from resume
                </Typography>
              )}
            </CardContent>
          </Card>

          {/* Raw Text Preview */}
          {activeResume.raw_text && (
            <Card>
              <CardContent>
                <Box display="flex" alignItems="center" mb={2}>
                  <Description sx={{ mr: 1, color: 'primary.main' }} />
                  <Typography variant="h6" fontWeight="bold">
                    Raw Text Preview
                  </Typography>
                </Box>
                <Paper
                  variant="outlined"
                  sx={{
                    p: 2,
                    maxHeight: 400,
                    overflow: 'auto',
                    bgcolor: 'grey.50',
                  }}
                >
                  <Typography
                    variant="body2"
                    component="pre"
                    sx={{
                      whiteSpace: 'pre-wrap',
                      wordWrap: 'break-word',
                      fontFamily: 'monospace',
                      fontSize: '0.875rem',
                    }}
                  >
                    {activeResume.raw_text.substring(0, 2000)}
                    {activeResume.raw_text.length > 2000 && '...'}
                  </Typography>
                </Paper>
              </CardContent>
            </Card>
          )}

          <Box mt={3} display="flex" gap={2}>
            <Button
              variant="contained"
              onClick={() => navigate('/resume')}
            >
              Upload New Resume
            </Button>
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

export default ResumeAnalysis

