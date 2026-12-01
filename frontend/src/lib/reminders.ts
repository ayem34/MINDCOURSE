// Rappels de tâches par notification du navigateur.
//
// Limite actuelle : les notifications partent quand l'application est ouverte
// (ou installée et lancée). Des rappels envoyés par le serveur, application
// fermée, demanderont un service « Web Push » (prévu plus tard).

import { api } from './api'
import { isoInDays, todayIso } from './format'

const SENT_KEY = 'mindcourse.reminders.sent'

export function remindersSupported(): boolean {
  return 'Notification' in window
}

export function remindersEnabled(): boolean {
  return remindersSupported() && Notification.permission === 'granted'
}

export async function enableReminders(): Promise<boolean> {
  if (!remindersSupported()) return false
  const permission = await Notification.requestPermission()
  if (permission === 'granted') void checkReminders()
  return permission === 'granted'
}

/** Une notification par jour au plus, qui résume ce qui est à faire aujourd'hui et demain. */
export async function checkReminders(): Promise<void> {
  if (!remindersEnabled()) return
  const today = todayIso()
  if (localStorage.getItem(SENT_KEY) === today) return
  try {
    const tasks = await api.tasks({ status: 'todo' })
    const tomorrowIso = isoInDays(1)
    const dueToday = tasks.filter((t) => t.due_date && t.due_date <= today)
    const dueTomorrow = tasks.filter((t) => t.due_date === tomorrowIso)
    if (!dueToday.length && !dueTomorrow.length) return
    const lines = [
      ...dueToday.map((t) => `Aujourd'hui : ${t.title}`),
      ...dueTomorrow.map((t) => `Demain : ${t.title}`),
    ]
    new Notification('MindCourse — à faire', { body: lines.slice(0, 5).join('\n'), icon: '/icon-192.png', tag: 'mindcourse-reminder' })
    localStorage.setItem(SENT_KEY, today)
  } catch {
    // Hors ligne ou session expirée : on réessaiera plus tard.
  }
}

export function startReminders() {
  void checkReminders()
  window.setInterval(() => void checkReminders(), 30 * 60_000)
}
