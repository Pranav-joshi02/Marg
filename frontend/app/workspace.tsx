'use client'

import { useEffect } from 'react'
import { BrowserRouter } from 'react-router-dom'
import { App } from '../src/app'

export default function Workspace() {
  useEffect(() => {
    if (process.env.NODE_ENV === 'production' && 'serviceWorker' in navigator) {
      void navigator.serviceWorker.register('/sw.js').catch(console.error)
    }
  }, [])
  return <BrowserRouter><App /></BrowserRouter>
}
