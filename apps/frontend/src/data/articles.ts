
export type Article = {
  id: number
  title: string
  excerpt: string
  category: string
  source: string
  time: string
  readTime: string
  author: string
  icon: string
  theme: string
  featured?: boolean
}

export const categories = [
  'All News',
  'Cyber Attacks',
  'Vulnerabilities',
  'Data Breaches',
  'Malware',
  'AI Security',
  'Research',
]

export const articles: Article[] = [
  {
    id: 1,
    title: 'Critical security vulnerability puts enterprise systems at risk',
    excerpt:
      'Security researchers have disclosed a serious vulnerability that could expose enterprise infrastructure to remote attacks.',
    category: 'Vulnerabilities',
    source: 'Security Research Desk',
    time: '12 min ago',
    readTime: '5 min read',
    author: 'Editorial Team',
    icon: '⚠',
    theme: 'purple',
    featured: true,
  },
  {
    id: 2,
    title: 'New phishing campaign targets corporate email accounts',
    excerpt:
      'A sophisticated phishing campaign is using convincing email messages to target employees across multiple industries.',
    category: 'Cyber Attacks',
    source: 'Threat Intelligence',
    time: '35 min ago',
    readTime: '4 min read',
    author: 'News Desk',
    icon: '🎯',
    theme: 'blue',
  },
  {
    id: 3,
    title: 'Researchers uncover a new malware distribution technique',
    excerpt:
      'The latest research highlights how attackers are changing their delivery methods to evade traditional security controls.',
    category: 'Malware',
    source: 'Malware Research',
    time: '1 hour ago',
    readTime: '6 min read',
    author: 'Research Team',
    icon: '⌘',
    theme: 'orange',
  },
  {
    id: 4,
    title: 'AI security: Researchers examine emerging attack surfaces',
    excerpt:
      'A new security analysis explores the risks introduced by AI-powered applications and connected services.',
    category: 'AI Security',
    source: 'AI Security Lab',
    time: '2 hours ago',
    readTime: '7 min read',
    author: 'Editorial Team',
    icon: '✳',
    theme: 'green',
  },
  {
    id: 5,
    title: 'Large-scale data exposure raises privacy concerns',
    excerpt:
      'An investigation into exposed information highlights the importance of access controls and responsible data handling.',
    category: 'Data Breaches',
    source: 'Security Monitor',
    time: '3 hours ago',
    readTime: '4 min read',
    author: 'News Desk',
    icon: '◈',
    theme: 'pink',
  },
  {
    id: 6,
    title: 'Security experts publish new defensive research',
    excerpt:
      'The research community shares practical findings that can help organizations strengthen their security posture.',
    category: 'Research',
    source: 'Research Journal',
    time: '5 hours ago',
    readTime: '8 min read',
    author: 'Research Team',
    icon: '⌕',
    theme: 'cyan',
  },
  {
    id: 7,
    title: 'Organizations urged to review cloud security configurations',
    excerpt:
      'Security teams are encouraged to review permissions, credentials and exposed services across cloud environments.',
    category: 'Vulnerabilities',
    source: 'Cloud Security Desk',
    time: '6 hours ago',
    readTime: '5 min read',
    author: 'Editorial Team',
    icon: '☁',
    theme: 'blue',
  },
  {
    id: 8,
    title: 'Cybersecurity teams share incident response guidance',
    excerpt:
      'New guidance focuses on preparation, detection and recovery during cybersecurity incidents.',
    category: 'Research',
    source: 'Security Research Desk',
    time: '8 hours ago',
    readTime: '6 min read',
    author: 'News Desk',
    icon: '⌁',
    theme: 'green',
  },
]

export const trending = [
  'Understanding modern ransomware operations',
  'The changing landscape of cloud security',
  'Why multi-factor authentication matters',
  'AI-powered threats and defensive strategies',
]
