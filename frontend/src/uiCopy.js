// Minimal UI copy for the most visible chrome. Learning content keeps using the
// existing per-session feedback language; this only translates navigation.
export const navCopy = {
  en: {
    home: 'Home',
    study: 'Study Mode',
    dashboard: 'Dashboard',
    setup: 'New Material',
    viva: 'Programming Viva',
    replay: 'Execution Replay',
    languageLabel: 'Navigation language',
  },
  ta: {
    home: 'முகப்பு',
    study: 'படிப்பு பயன்முறை',
    dashboard: 'கட்டுப்பாட்டகம்',
    setup: 'புதிய பாடப்பொருள்',
    viva: 'நிரலாக்க வைவா',
    replay: 'செயல்பாட்டு மறுஇயக்கம்',
    languageLabel: 'வழிசெலுத்தல் மொழி',
  },
}

export function getNavCopy(language) {
  return navCopy[language] || navCopy.en
}
