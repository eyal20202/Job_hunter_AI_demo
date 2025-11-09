import React, { createContext, useContext, useMemo, useState, useEffect } from 'react'

import dictionary from '../i18n/dictionary'

const FALLBACK_LANGUAGE = 'en'

const LanguageContext = createContext({
  language: 'he',
  toggleLanguage: () => {},
  t: (key, fallback) => fallback ?? key,
})

const getTranslationValue = (language, key) => {
  const source = dictionary[language] || dictionary[FALLBACK_LANGUAGE] || {}
  return key.split('.').reduce((acc, segment) => {
    if (acc && typeof acc === 'object' && segment in acc) {
      return acc[segment]
    }
    return undefined
  }, source)
}

const getInitialLanguage = () => {
  if (typeof window !== 'undefined') {
    const stored = window.localStorage.getItem('appLanguage')
    if (stored) {
      return stored
    }
  }
  return 'he'
}

export const LanguageProvider = ({ children }) => {
  const [language, setLanguage] = useState(getInitialLanguage)

  useEffect(() => {
    if (typeof document !== 'undefined') {
      document.body.dir = language === 'he' ? 'rtl' : 'ltr'
    }
    if (typeof window !== 'undefined') {
      window.localStorage.setItem('appLanguage', language)
    }
  }, [language])

  const value = useMemo(() => {
    const toggleLanguage = () => {
      setLanguage((prev) => (prev === 'he' ? 'en' : 'he'))
    }

    const translate = (key, fallback) => {
      if (!key) {
        return fallback ?? ''
      }

      const primary = getTranslationValue(language, key)
      if (typeof primary === 'string') {
        return primary
      }

      if (language !== FALLBACK_LANGUAGE) {
        const fallbackValue = getTranslationValue(FALLBACK_LANGUAGE, key)
        if (typeof fallbackValue === 'string') {
          return fallbackValue
        }
      }

      return fallback ?? key
    }

    return { language, toggleLanguage, t: translate }
  }, [language])

  return <LanguageContext.Provider value={value}>{children}</LanguageContext.Provider>
}

export const useLanguage = () => useContext(LanguageContext)

