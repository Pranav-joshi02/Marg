import type { ReactNode } from 'react'
import '../src/styles.css'

export const metadata = { title: 'MARG | Highway Evidence Workspace', manifest: '/manifest.webmanifest', icons: '/marg.svg' }

export default function Layout({ children }: { children: ReactNode }) {
  return <html lang="en"><body>{children}</body></html>
}
