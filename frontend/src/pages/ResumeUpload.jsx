import React, { useState } from 'react'
import {
  Container,
  Paper,
  Typography,
  Button,
  Box,
  Alert,
  List,
  ListItem,
  ListItemText,
  AppBar,
  Toolbar,
} from '@mui/material'
import { useNavigate } from 'react-router-dom'
import { useAuth } from '../contexts/AuthContext'
import { useQuery, useMutation, useQueryClient } from 'react-query'
import api from '../services/api'

const ResumeUpload = () => {
  const { user, logout } = useAuth()
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const [file, setFile] = useState(null)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')

  const { data: resumes } = useQuery('resumes', async () => {
    const response = await api.get('/resumes/')
    return response.data
  })

  const uploadMutation = useMutation(
    async (formData) => {
      const response = await api.post('/resumes/upload', formData, {
        headers: {
          'Content-Type': 'multipart/form-data',
        },
      })
      return response.data
    },
    {
      onSuccess: () => {
        queryClient.invalidateQueries('resumes')
        setSuccess('Resume uploaded and parsed successfully!')
        setFile(null)
      },
      onError: (error) => {
        console.error('Upload error:', error)
        const errorDetail = error.response?.data?.detail
        if (typeof errorDetail === 'string') {
          setError(errorDetail)
        } else if (Array.isArray(errorDetail)) {
          setError(errorDetail.map(err => err.msg || err).join(', '))
        } else {
          setError(error.message || 'Upload failed')
        }
      },
    }
  )

  const handleFileChange = (e) => {
    const selectedFile = e.target.files[0]
    if (selectedFile) {
      if (selectedFile.type !== 'application/pdf' && selectedFile.type !== 'application/vnd.openxmlformats-officedocument.wordprocessingml.document') {
        setError('Please upload a PDF or DOCX file')
        return
      }
      setFile(selectedFile)
      setError('')
      setSuccess('')
    }
  }

  const handleUpload = () => {
    if (!file) {
      setError('Please select a file')
      return
    }

    const formData = new FormData()
    formData.append('file', file)
    uploadMutation.mutate(formData)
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
          <Button color="inherit" onClick={logout}>
            Logout
          </Button>
        </Toolbar>
      </AppBar>

      <Container maxWidth="md" sx={{ mt: 4, mb: 4 }}>
        <Typography variant="h4" component="h1" gutterBottom>
          Upload Resume
        </Typography>

        <Paper elevation={3} sx={{ p: 4, mt: 2 }}>
          {error && (
            <Alert severity="error" sx={{ mb: 2 }}>
              {error}
            </Alert>
          )}

          {success && (
            <Alert severity="success" sx={{ mb: 2 }}>
              {success}
            </Alert>
          )}

          <Box sx={{ mb: 3 }}>
            <input
              accept=".pdf,.docx"
              style={{ display: 'none' }}
              id="resume-upload"
              type="file"
              onChange={handleFileChange}
            />
            <label htmlFor="resume-upload">
              <Button variant="outlined" component="span" fullWidth>
                Select Resume (PDF or DOCX)
              </Button>
            </label>
            {file && (
              <Typography variant="body2" sx={{ mt: 1 }}>
                Selected: {file.name}
              </Typography>
            )}
          </Box>

          <Button
            variant="contained"
            color="primary"
            fullWidth
            onClick={handleUpload}
            disabled={!file || uploadMutation.isLoading}
          >
            {uploadMutation.isLoading ? 'Uploading...' : 'Upload and Parse Resume'}
          </Button>
        </Paper>

        {resumes && resumes.length > 0 && (
          <Paper elevation={3} sx={{ p: 4, mt: 4 }}>
            <Box display="flex" justifyContent="space-between" alignItems="center" mb={2}>
              <Typography variant="h6" gutterBottom>
                Your Resumes
              </Typography>
              <Button
                variant="contained"
                onClick={() => navigate('/resume-analysis')}
              >
                View Analysis
              </Button>
            </Box>
            <List>
              {resumes.map((resume) => (
                <ListItem key={resume.id}>
                  <ListItemText
                    primary={resume.filename}
                    secondary={`Uploaded: ${new Date(resume.created_at).toLocaleDateString()} • ${resume.skills?.length || 0} skills extracted`}
                  />
                </ListItem>
              ))}
            </List>
          </Paper>
        )}
      </Container>
    </>
  )
}

export default ResumeUpload

