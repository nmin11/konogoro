export const THEME_KEY = "theme";

/**
 * Runs in <head> before the first paint, so a dark page never flashes light.
 * The stored choice wins; without one the theme follows the system setting.
 */
export const THEME_SCRIPT = `(function(){try{var t=localStorage.getItem(${JSON.stringify(THEME_KEY)})}catch(e){}if(t!=="light"&&t!=="dark"){t=matchMedia("(prefers-color-scheme: dark)").matches?"dark":"light"}document.documentElement.dataset.theme=t})()`;
