import { useEffect } from 'react'

const SITE_NAME = 'Mini Hacker News'
const DEFAULT_TITLE = SITE_NAME
const DEFAULT_DESCRIPTION =
  'Mini Hacker News — independent cybersecurity news, vulnerabilities, threat intelligence and research.'

type SeoMeta = {
  title?: string | null
  description?: string | null
  url?: string | null
  type?: string
}

function upsertMeta(attr: 'name' | 'property', key: string, content: string) {
  let el = document.head.querySelector<HTMLMetaElement>(
    `meta[${attr}="${key}"]`,
  )
  if (!el) {
    el = document.createElement('meta')
    el.setAttribute(attr, key)
    document.head.appendChild(el)
  }
  el.setAttribute('content', content)
}

function removeMeta(attr: 'name' | 'property', key: string) {
  document.head
    .querySelector(`meta[${attr}="${key}"]`)
    ?.remove()
}

function upsertCanonical(href: string | null) {
  let el = document.head.querySelector<HTMLLinkElement>('link[rel="canonical"]')
  if (!href) {
    el?.remove()
    return
  }
  if (!el) {
    el = document.createElement('link')
    el.setAttribute('rel', 'canonical')
    document.head.appendChild(el)
  }
  el.setAttribute('href', href)
}

export function useSeoMeta({ title, description, url, type = 'website' }: SeoMeta) {
  useEffect(() => {
    const pageTitle = title ? `${title} — ${SITE_NAME}` : DEFAULT_TITLE
    const pageDescription = description?.trim() || DEFAULT_DESCRIPTION

    document.title = pageTitle
    upsertMeta('name', 'description', pageDescription)
    upsertMeta('property', 'og:title', pageTitle)
    upsertMeta('property', 'og:description', pageDescription)
    upsertMeta('property', 'og:type', type)
    upsertMeta('name', 'twitter:card', 'summary')
    upsertMeta('name', 'twitter:title', pageTitle)
    upsertMeta('name', 'twitter:description', pageDescription)

    if (url) {
      upsertMeta('property', 'og:url', url)
      upsertCanonical(url)
    } else {
      removeMeta('property', 'og:url')
      upsertCanonical(null)
    }

    return () => {
      document.title = DEFAULT_TITLE
      upsertMeta('name', 'description', DEFAULT_DESCRIPTION)
      removeMeta('property', 'og:title')
      removeMeta('property', 'og:description')
      removeMeta('property', 'og:type')
      removeMeta('property', 'og:url')
      removeMeta('name', 'twitter:card')
      removeMeta('name', 'twitter:title')
      removeMeta('name', 'twitter:description')
      upsertCanonical(null)
    }
  }, [title, description, url, type])
}
