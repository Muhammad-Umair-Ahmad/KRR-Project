import { Wheat, Apple, Sprout } from 'lucide-react';
export function CropIcon({ crop, size=22 }: {crop: string;size?: number}) {
  if(crop==='Tomato')return <Apple size={size} aria-hidden="true"/>;
  if(crop==='Potato')return <Sprout size={size} aria-hidden="true"/>;
  if(crop==='Wheat')return <Wheat size={size} strokeWidth={1.6} aria-hidden="true"/>;
  if(crop==='Cotton')return <svg width={size} height={size} viewBox="0 0 28 28" fill="none" stroke="currentColor" strokeWidth="1.5" aria-hidden="true"><path d="M14 24v-7m0 4-5-3m5 3 5-3"/><path d="M8 17a5 5 0 0 1-3-8 4 4 0 0 1 6-4 4 4 0 0 1 7 0 4 4 0 0 1 5 6 5 5 0 0 1-3 6Z"/></svg>;
  return <svg width={size} height={size} viewBox="0 0 28 28" fill="none" stroke="currentColor" strokeWidth="1.5" aria-hidden="true"><path d="M8 25c1-12 4-19 10-22M10 18c6 0 11-3 13-8"/><path d="m14 8-4-4m2 10-5-3m4 9-5-2"/><ellipse cx="20" cy="7" rx="1.5" ry="3" transform="rotate(25 20 7)"/><ellipse cx="22" cy="13" rx="1.5" ry="3" transform="rotate(45 22 13)"/><ellipse cx="17" cy="16" rx="1.5" ry="3" transform="rotate(45 17 16)"/></svg>;
}
