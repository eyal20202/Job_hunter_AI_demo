import React, { useMemo } from 'react'
import { Routes, Route, Navigate } from 'react-router-dom'
import { ThemeProvider, createTheme, responsiveFontSizes } from '@mui/material/styles'
import CssBaseline from '@mui/material/CssBaseline'
import Login from './pages/Login'
import Register from './pages/Register'
import Dashboard from './pages/Dashboard'
import ResumeUpload from './pages/ResumeUpload'
import ResumeAnalysis from './pages/ResumeAnalysis'
import KeywordsAnalysis from './pages/KeywordsAnalysis'
import JobSearchHistory from './pages/JobSearchHistory'
import Jobs from './pages/Jobs'
import Applications from './pages/Applications'
import Chat from './pages/Chat'
import Guide from './pages/Guide'
import Automation from './pages/Automation'
import PrivateRoute from './components/PrivateRoute'
import { AuthProvider } from './contexts/AuthContext'
import { LanguageProvider, useLanguage } from './contexts/LanguageContext'

const AppContent = () => {
  const { language } = useLanguage()
  const isHebrew = language === 'he'

  const theme = useMemo(() => responsiveFontSizes(createTheme({
    direction: isHebrew ? 'rtl' : 'ltr',
    palette: {
      mode: 'light',
      primary: {
        main: '#0052cc',
        light: '#4c8bf5',
        dark: '#003a99',
      },
      secondary: {
        main: '#00c9a7',
        light: '#4fe3c8',
        dark: '#00937a',
      },
      background: {
        default: '#0b1b2b',
        paper: 'rgba(12, 31, 48, 0.9)',
      },
      text: {
        primary: '#f5f6fa',
        secondary: '#c7d2e1',
      },
    },
    typography: {
      fontFamily: isHebrew
        ? ['"Rubik"', '"Assistant"', '"Heebo"', 'sans-serif'].join(',')
        : ['"Inter"', '"Rubik"', 'sans-serif'].join(','),
      h1: { fontWeight: 600 },
      h2: { fontWeight: 600 },
      h3: { fontWeight: 600 },
      h4: { fontWeight: 600 },
      button: { borderRadius: 12, textTransform: 'none', fontWeight: 600 },
    },
    shape: {
      borderRadius: 18,
    },
    components: {
      MuiPaper: {
        styleOverrides: {
          root: {
            backgroundImage: 'linear-gradient(135deg, rgba(17, 34, 51, 0.85), rgba(13, 66, 121, 0.65))',
            backdropFilter: 'blur(18px)',
            border: '1px solid rgba(255, 255, 255, 0.06)',
          },
        },
      },
      MuiAppBar: {
        styleOverrides: {
          root: {
            backgroundImage: 'linear-gradient(135deg, #001f3f 0%, #0047ab 50%, #0073ff 100%)',
            boxShadow: '0 10px 30px rgba(0, 35, 98, 0.3)',
          },
        },
      },
      MuiContainer: {
        styleOverrides: {
          root: {
            paddingInlineEnd: '24px',
            paddingInlineStart: '24px',
          },
        },
      },
    },
  })), [])

  return (
    <ThemeProvider theme={theme}>
      <CssBaseline />
      <AuthProvider>
        <div dir={isHebrew ? 'rtl' : 'ltr'}>
          <Routes>
            <Route path="/login" element={<Login />} />
            <Route path="/register" element={<Register />} />
            <Route
              path="/dashboard"
              element={
                <PrivateRoute>
                  <Dashboard />
                </PrivateRoute>
              }
            />
            <Route
              path="/resume"
              element={
                <PrivateRoute>
                  <ResumeUpload />
                </PrivateRoute>
              }
            />
            <Route
              path="/resume-analysis"
              element={
                <PrivateRoute>
                  <ResumeAnalysis />
                </PrivateRoute>
              }
            />
            <Route
              path="/keywords"
              element={
                <PrivateRoute>
                  <KeywordsAnalysis />
                </PrivateRoute>
              }
            />
            <Route
              path="/search-history"
              element={
                <PrivateRoute>
                  <JobSearchHistory />
                </PrivateRoute>
              }
            />
            <Route
              path="/jobs"
              element={
                <PrivateRoute>
                  <Jobs />
                </PrivateRoute>
              }
            />
            <Route
              path="/applications"
              element={
                <PrivateRoute>
                  <Applications />
                </PrivateRoute>
              }
            />
            <Route
              path="/chat"
              element={
                <PrivateRoute>
                  <Chat />
                </PrivateRoute>
              }
            />
            <Route
              path="/automation"
              element={
                <PrivateRoute>
                  <Automation />
                </PrivateRoute>
              }
            />
            <Route
              path="/guide"
              element={
                <PrivateRoute>
                  <Guide />
                </PrivateRoute>
              }
            />
            <Route path="/" element={<Navigate to="/dashboard" replace />} />
          </Routes>
        </div>
      </AuthProvider>
    </ThemeProvider>
  )
}

function App() {
  return (
    <LanguageProvider>
      <AppContent />
    </LanguageProvider>
  )
}

export default App

