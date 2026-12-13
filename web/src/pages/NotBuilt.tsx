// Placeholder for pages not built yet. Replace each with the real page (see web/README.md).
import type { ReactNode } from 'react'
import { Page, PageHeader } from '../components/AppShell'

export function NotBuilt({ title, design, children }: { title: string; design: string; children?: ReactNode }) {
  return (
    <Page>
      <PageHeader title={title} lede={`Not built yet. Design: docs/design/screens/${design}`} />
      {children}
    </Page>
  )
}
