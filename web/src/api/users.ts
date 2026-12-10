import { call } from './client'
import type { User } from './types'

export const listUsers = () => call<User[]>('/users')

export const createUser = (user: Partial<User>) =>
  call<User>('/users', { method: 'POST', body: JSON.stringify(user) })

export const changeUser = (id: string, user: Partial<User>) =>
  call<User>(`/users/${id}`, { method: 'PATCH', body: JSON.stringify(user) })
