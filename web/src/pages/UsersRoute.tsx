import { useOutletContext } from 'react-router-dom'
import type { Me } from '../api'
import Users from './Users'

// W16 needs the signed-in user's profile (rank, manageable roles). The layout loads it once.
export default function UsersRoute() {
  const me = useOutletContext<Me | undefined>()
  return me ? <Users me={me} /> : null
}
