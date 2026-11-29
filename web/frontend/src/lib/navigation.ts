/** The root always shows the intro; /chat remains directly addressable. */
export function pageFor(path:string){return /^\/chat\/?$/.test(path)?'chat':'welcome';}
