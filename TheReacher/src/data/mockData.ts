export type Resume = {
  id: number
  name: string
  version?: string
  description?: string
  url?: string
}

export const getMockResumes = (): Resume[] => [
  { id: 1, name: 'Senior Dev Resume', version: 'v1', description: 'Experienced React developer' },
  { id: 2, name: 'Product Manager Resume', version: 'v2', description: 'PM with 5+ years' },
]

export type Template = {
  id: number
  name: string
  description?: string
  subject: string
  body: string
  resume_version_id?: number
}

export const getMockTemplates = (): Template[] => [
  {
    id: 1,
    name: 'Welcome Template',
    description: 'Greeting for new users',
    subject: 'Welcome {first_name} {last_name}',
    body: 'Hi {first_name},\n\nThanks for joining. Your resume (version {resume_version_id}) looks great.',
    resume_version_id: 1,
  },
]
