import React, { useState, useEffect, useRef } from 'react'
import {
  Box,
  Paper,
  TextField,
  IconButton,
  Typography,
  List,
  ListItem,
  ListItemText,
  Chip,
  CircularProgress,
} from '@mui/material'
import SendIcon from '@mui/icons-material/Send'
import SmartToyIcon from '@mui/icons-material/SmartToy'
import PersonIcon from '@mui/icons-material/Person'
import api from '../services/api'

const Chat = () => {
  const [messages, setMessages] = useState([])
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const [suggestions, setSuggestions] = useState([])
  const messagesEndRef = useRef(null)

  useEffect(() => {
    // Initial greeting
    setMessages([{
      role: 'assistant',
      content: 'שלום! אני עוזר AI של Personal Job Hunter. אני יכול לעזור עם שאלות על המשרות, הקורות חיים, התאמות, או כל דבר אחר הקשור לחיפוש עבודה. מה תרצה לדעת?',
      suggestions: [
        'איך להעלות קורות חיים?',
        'מה המשרות המתאימות לי?',
        'איך לשפר את הקורות חיים?',
        'מה הסטטוס של הבקשות שלי?'
      ]
    }])
  }, [])

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  const handleSend = async () => {
    if (!input.trim() || loading) return

    const userMessage = input.trim()
    setInput('')
    setLoading(true)

    // Add user message
    setMessages(prev => [...prev, { role: 'user', content: userMessage }])

    try {
      const response = await api.post('/chat/chat', {
        message: userMessage,
      })

      // Add assistant response
      setMessages(prev => [...prev, {
        role: 'assistant',
        content: response.data.response,
        suggestions: response.data.suggestions || []
      }])
      setSuggestions(response.data.suggestions || [])
    } catch (error) {
      console.error('Error sending message:', error)
      setMessages(prev => [...prev, {
        role: 'assistant',
        content: 'מצטער, אירעה שגיאה. נסה שוב מאוחר יותר.',
        suggestions: []
      }])
    } finally {
      setLoading(false)
    }
  }

  const handleSuggestionClick = (suggestion) => {
    setInput(suggestion)
    handleSend()
  }

  const handleKeyPress = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      handleSend()
    }
  }

  return (
    <Box sx={{ height: '100vh', display: 'flex', flexDirection: 'column', p: 2 }}>
      <Paper sx={{ flex: 1, display: 'flex', flexDirection: 'column', mb: 2, overflow: 'hidden' }}>
        {/* Header */}
        <Box sx={{ p: 2, borderBottom: 1, borderColor: 'divider', bgcolor: 'primary.main', color: 'white' }}>
          <Typography variant="h6" sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
            <SmartToyIcon />
            עוזר AI - Personal Job Hunter
          </Typography>
        </Box>

        {/* Messages */}
        <Box sx={{ flex: 1, overflow: 'auto', p: 2 }}>
          <List>
            {messages.map((msg, index) => (
              <ListItem
                key={index}
                sx={{
                  flexDirection: msg.role === 'user' ? 'row-reverse' : 'row',
                  alignItems: 'flex-start',
                  mb: 2,
                }}
              >
                <Box
                  sx={{
                    display: 'flex',
                    alignItems: 'center',
                    gap: 1,
                    flexDirection: msg.role === 'user' ? 'row-reverse' : 'row',
                    maxWidth: '70%',
                  }}
                >
                  {msg.role === 'assistant' ? (
                    <SmartToyIcon color="primary" sx={{ mt: 1 }} />
                  ) : (
                    <PersonIcon color="action" sx={{ mt: 1 }} />
                  )}
                  <Paper
                    sx={{
                      p: 2,
                      bgcolor: msg.role === 'user' ? 'primary.main' : 'grey.100',
                      color: msg.role === 'user' ? 'white' : 'text.primary',
                      borderRadius: 2,
                    }}
                  >
                    <ListItemText
                      primary={msg.content}
                      primaryTypographyProps={{
                        sx: { whiteSpace: 'pre-wrap', direction: 'rtl', textAlign: 'right' }
                      }}
                    />
                    {msg.suggestions && msg.suggestions.length > 0 && (
                      <Box sx={{ mt: 2, display: 'flex', flexWrap: 'wrap', gap: 1, direction: 'rtl' }}>
                        {msg.suggestions.map((suggestion, idx) => (
                          <Chip
                            key={idx}
                            label={suggestion}
                            onClick={() => handleSuggestionClick(suggestion)}
                            sx={{ cursor: 'pointer', direction: 'rtl' }}
                            size="small"
                          />
                        ))}
                      </Box>
                    )}
                  </Paper>
                </Box>
              </ListItem>
            ))}
            {loading && (
              <ListItem>
                <CircularProgress size={24} />
                <Typography sx={{ ml: 2 }}>מחפש תשובה...</Typography>
              </ListItem>
            )}
            <div ref={messagesEndRef} />
          </List>
        </Box>

        {/* Input */}
        <Box sx={{ p: 2, borderTop: 1, borderColor: 'divider' }}>
          <Box sx={{ display: 'flex', gap: 1, direction: 'rtl' }}>
            <TextField
              fullWidth
              multiline
              maxRows={4}
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyPress={handleKeyPress}
              placeholder="שאל שאלה..."
              variant="outlined"
              disabled={loading}
              dir="rtl"
              sx={{ direction: 'rtl' }}
            />
            <IconButton
              color="primary"
              onClick={handleSend}
              disabled={!input.trim() || loading}
              sx={{ alignSelf: 'flex-end' }}
            >
              <SendIcon />
            </IconButton>
          </Box>
          {suggestions.length > 0 && (
            <Box sx={{ mt: 1, display: 'flex', flexWrap: 'wrap', gap: 1, direction: 'rtl' }}>
              {suggestions.map((suggestion, idx) => (
                <Chip
                  key={idx}
                  label={suggestion}
                  onClick={() => handleSuggestionClick(suggestion)}
                  sx={{ cursor: 'pointer', direction: 'rtl' }}
                  size="small"
                  variant="outlined"
                />
              ))}
            </Box>
          )}
        </Box>
      </Paper>
    </Box>
  )
}

export default Chat

