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
  AppBar,
  Toolbar,
  Button,
  Alert,
  List,
  ListItem,
  ListItemText,
  Divider,
  LinearProgress,
} from '@mui/material'
import {
  Code,
  TrendingUp,
  Psychology,
  Article,
} from '@mui/icons-material'
import { useNavigate } from 'react-router-dom'
import { useAuth } from '../contexts/AuthContext'
import { useQuery } from 'react-query'
import api from '../services/api'

const KeywordsAnalysis = () => {
  const { user, logout } = useAuth()
  const navigate = useNavigate()

  const { data: resumes, isLoading } = useQuery('resumes', async () => {
    try {
      const response = await api.get('/resumes/')
      return response.data
    } catch {
      return []
    }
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
            No resume found. Please upload a resume first to see keyword analysis.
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
  
  // Extract keywords from text
  const extractKeywordsFromText = (text) => {
    if (!text) return []
    const words = text.toLowerCase().match(/\b\w{4,}\b/g) || []
    const commonWords = ['that', 'this', 'with', 'from', 'have', 'been', 'will', 'your', 'work', 'team', 'company', 'years', 'experience']
    return [...new Set(words.filter(w => !commonWords.includes(w)))].slice(0, 50)
  }

  const textKeywords = activeResume.raw_text ? extractKeywordsFromText(activeResume.raw_text) : []

  // Categorize skills
  const techSkills = skills.filter(s => 
    ['python', 'javascript', 'java', 'react', 'node', 'sql', 'docker', 'aws', 'azure', 'git', 'linux'].some(tech => 
      s.toLowerCase().includes(tech)
    )
  )
  const softSkills = skills.filter(s => !techSkills.includes(s))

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
              Keywords Analysis 🔍
            </Typography>
            <Typography variant="body1" color="textSecondary">
              AI-powered keyword extraction and analysis from your resume
            </Typography>
          </Box>

          {/* Skills Keywords */}
          <Card sx={{ mb: 3 }}>
            <CardContent>
              <Box display="flex" alignItems="center" mb={2}>
                <Code sx={{ mr: 1, color: 'primary.main', fontSize: 32 }} />
                <Box>
                  <Typography variant="h6" fontWeight="bold">
                    Technical Skills ({skills.length})
                  </Typography>
                  <Typography variant="body2" color="textSecondary">
                    Extracted from resume parsing
                  </Typography>
                </Box>
              </Box>
              {skills.length > 0 ? (
                <Box display="flex" flexWrap="wrap" gap={1}>
                  {skills.map((skill, idx) => (
                    <Chip
                      key={idx}
                      label={skill}
                      color="primary"
                      size="medium"
                      sx={{ fontWeight: 'medium', fontSize: '0.95rem' }}
                    />
                  ))}
                </Box>
              ) : (
                <Alert severity="warning">No skills extracted from resume</Alert>
              )}
            </CardContent>
          </Card>

          {/* Keyword Categories */}
          <Grid container spacing={3} sx={{ mb: 3 }}>
            <Grid item xs={12} md={6}>
              <Card>
                <CardContent>
                  <Box display="flex" alignItems="center" mb={2}>
                    <TrendingUp sx={{ mr: 1, color: 'success.main' }} />
                    <Typography variant="h6" fontWeight="bold">
                      Tech Skills ({techSkills.length})
                    </Typography>
                  </Box>
                  {techSkills.length > 0 ? (
                    <Box display="flex" flexWrap="wrap" gap={1}>
                      {techSkills.map((skill, idx) => (
                        <Chip key={idx} label={skill} color="success" variant="outlined" />
                      ))}
                    </Box>
                  ) : (
                    <Typography variant="body2" color="textSecondary">
                      No technical skills found
                    </Typography>
                  )}
                </CardContent>
              </Card>
            </Grid>
            <Grid item xs={12} md={6}>
              <Card>
                <CardContent>
                  <Box display="flex" alignItems="center" mb={2}>
                    <Psychology sx={{ mr: 1, color: 'info.main' }} />
                    <Typography variant="h6" fontWeight="bold">
                      Other Skills ({softSkills.length})
                    </Typography>
                  </Box>
                  {softSkills.length > 0 ? (
                    <Box display="flex" flexWrap="wrap" gap={1}>
                      {softSkills.map((skill, idx) => (
                        <Chip key={idx} label={skill} color="info" variant="outlined" />
                      ))}
                    </Box>
                  ) : (
                    <Typography variant="body2" color="textSecondary">
                      No other skills found
                    </Typography>
                  )}
                </CardContent>
              </Card>
            </Grid>
          </Grid>

          {/* Experience Keywords */}
          {experience.length > 0 && (
            <Card sx={{ mb: 3 }}>
              <CardContent>
                <Box display="flex" alignItems="center" mb={2}>
                  <Article sx={{ mr: 1, color: 'primary.main' }} />
                  <Typography variant="h6" fontWeight="bold">
                    Experience Keywords
                  </Typography>
                </Box>
                <List>
                  {experience.map((exp, idx) => {
                    const expText = exp.description || JSON.stringify(exp)
                    const keywords = extractKeywordsFromText(expText).slice(0, 10)
                    return (
                      <React.Fragment key={idx}>
                        <ListItem>
                          <ListItemText
                            primary={
                              <Box>
                                <Typography variant="body1" fontWeight="medium" gutterBottom>
                                  {exp.title || exp.company || `Experience ${idx + 1}`}
                                </Typography>
                                <Box display="flex" flexWrap="wrap" gap={0.5} mt={1}>
                                  {keywords.map((keyword, kidx) => (
                                    <Chip key={kidx} label={keyword} size="small" variant="outlined" />
                                  ))}
                                </Box>
                              </Box>
                            }
                          />
                        </ListItem>
                        {idx < experience.length - 1 && <Divider />}
                      </React.Fragment>
                    )
                  })}
                </List>
              </CardContent>
            </Card>
          )}

          {/* Text Analysis Keywords */}
          {textKeywords.length > 0 && (
            <Card sx={{ mb: 3 }}>
              <CardContent>
                <Typography variant="h6" fontWeight="bold" gutterBottom>
                  All Keywords from Resume Text ({textKeywords.length})
                </Typography>
                <Typography variant="body2" color="textSecondary" gutterBottom>
                  Most frequently mentioned keywords extracted from full text
                </Typography>
                <Box display="flex" flexWrap="wrap" gap={1} mt={2}>
                  {textKeywords.slice(0, 50).map((keyword, idx) => (
                    <Chip
                      key={idx}
                      label={keyword}
                      size="small"
                      variant="outlined"
                    />
                  ))}
                </Box>
              </CardContent>
            </Card>
          )}

          {/* Statistics */}
          <Grid container spacing={3}>
            <Grid item xs={12} md={4}>
              <Card>
                <CardContent>
                  <Typography variant="h6" gutterBottom>
                    Total Skills
                  </Typography>
                  <Typography variant="h3" color="primary">
                    {skills.length}
                  </Typography>
                </CardContent>
              </Card>
            </Grid>
            <Grid item xs={12} md={4}>
              <Card>
                <CardContent>
                  <Typography variant="h6" gutterBottom>
                    Experience Entries
                  </Typography>
                  <Typography variant="h3" color="success.main">
                    {experience.length}
                  </Typography>
                </CardContent>
              </Card>
            </Grid>
            <Grid item xs={12} md={4}>
              <Card>
                <CardContent>
                  <Typography variant="h6" gutterBottom>
                    Education Entries
                  </Typography>
                  <Typography variant="h3" color="info.main">
                    {education.length}
                  </Typography>
                </CardContent>
              </Card>
            </Grid>
          </Grid>

          <Box mt={3} display="flex" gap={2}>
            <Button
              variant="contained"
              onClick={() => navigate('/resume-analysis')}
            >
              View Full Resume Analysis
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

export default KeywordsAnalysis

