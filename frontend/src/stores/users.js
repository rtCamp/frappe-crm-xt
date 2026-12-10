// Minimal shim matching CRM's usersStore interface.
// Reads user info from window.frappe.boot.user_info which the CRM SPA populates.
export function usersStore() {
  // user_info is keyed by user ID. Callers may pass an email (e.g. an attendee), which from
  // Frappe v17 is not the user ID, so fall back to the entry with that email.
  function findUserInfo(user) {
    const info = window.frappe?.boot?.user_info || {}
    if (!user) return {}
    if (info[user]) return info[user]
    const email = String(user).toLowerCase()
    return (
      Object.values(info).find((u) => u?.email?.toLowerCase() === email) || {}
    )
  }

  function getUser(email) {
    const u = findUserInfo(email)
    return {
      name: email,
      email: email,
      full_name:
        u.fullname || u.full_name || email?.split('@')[0] || email || '',
      first_name: email?.split('@')[0] || email || '',
      last_name: '',
      user_image: u.image || u.user_image || null,
      role: null,
    }
  }
  return { getUser }
}
