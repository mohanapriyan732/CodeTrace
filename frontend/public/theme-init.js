(function () {
  try {
    var stored = window.localStorage.getItem('noevanta-theme')
    var theme =
      stored || (window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light')
    document.documentElement.dataset.theme = theme
  } catch (error) {
    document.documentElement.dataset.theme = 'light'
  }
})()
