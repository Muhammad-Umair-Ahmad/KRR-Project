/** Browser-local onboarding preference; farm context remains in the session store. */
const key='kisan-welcome-complete';
export function completeWelcome(){try{localStorage.setItem(key,'1');}catch{/* Direct /chat links still work without storage. */}}
export function hasCompletedWelcome(){try{return localStorage.getItem(key)==='1';}catch{return false;}}
export function pageFor(path:string){return /^\/chat\/?$/.test(path)?'chat':'welcome';}
export function shouldSkipWelcome(path:string,search:string,completed:boolean){return path==='/'&&completed&&!new URLSearchParams(search).has('welcome');}
