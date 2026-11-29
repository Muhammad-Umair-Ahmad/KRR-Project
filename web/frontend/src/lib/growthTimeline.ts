/** Pure, scroll-addressable choreography. No growth state is integrated over time. */
export const clamp=(n:number)=>Math.max(0,Math.min(1,n));
export const smooth=(a:number,b:number,p:number)=>{const t=clamp((p-a)/(b-a));return t*t*(3-2*t);};
export const PHASES=[
  {name:'Welcome',shortText:'Welcome, Kisan bhai. Grow through this story, then open your farming assistant.',range:'00—20',title:'Every good season starts here.',text:'A little soil. A little possibility. Welcome to Kisan Zindabad, your companion for source-backed agricultural guidance.',instruction:'Scroll to plant your first seed.',label:'BARE SOIL',urdu:'ہر فصل کی ابتدا، ایک امید'},
  {name:'Plant',shortText:'Start with your region, crop and planning date so the guidance matches your field.',range:'20—40',title:'Start with the right questions.',text:'Tell us where you farm, what you want to grow and when you plan to sow. Your local context is the seed of a useful answer.',instruction:'Your region. Your crop. Your season.',label:'PLANT THE SEED',urdu:'صحیح سوال، بہتر آغاز'},
  {name:'Water',shortText:'Add water supply, crop stage or symptoms. Missing details become follow-up questions.',range:'40—60',title:'Give your question some context.',text:'Add your water supply, crop stage or observed symptoms. The assistant asks follow-up questions when the evidence needs a little more care.',instruction:'A little detail helps understanding grow.',label:'WATER & SPROUT',urdu:'تھوڑی توجہ، نئی کونپل'},
  {name:'Nourish',shortText:'Connect agricultural sources with explicit rules. Inspect citations and follow the reasoning.',range:'60—80',title:'Let knowledge take root.',text:'Agricultural records connect through the knowledge graph. Explicit rules check crop, region and timing, while cited sources let you inspect the answer.',instruction:'Explore the sources. Follow the reasoning.',label:'NOURISH WITH KNOWLEDGE',urdu:'علم سے جڑی مضبوط بنیاد'},
  {name:'Harvest',shortText:'Your assistant is ready. Ask about your crop and check the sources behind each answer.',range:'80—100',title:'Ready for a clearer next step.',text:'Ask about crop calendars, varieties, possible symptom causes and management evidence. When a source is missing, the assistant tells you.',instruction:'Your field. Your questions. Let’s begin.',label:'A SEASON OF POSSIBILITY',urdu:'کسان کا ساتھی، ہر قدم پر'},
] as const;
export function growthAt(value:number){
  const p=clamp(value);
  return {progress:p,stage:Math.min(4,Math.floor(p*5)),
    seed:1-smooth(.355,.39,p),seedDrop:smooth(.215,.32,p),seedAppear:smooth(.2,.215,p),
    hole:smooth(.27,.32,p)*(1-smooth(.35,.4,p)),
    sprout:smooth(.44,.59,p),stalk:smooth(.57,.84,p),branches:smooth(.61,.83,p),
    canopy:smooth(.65,.91,p),harvest:smooth(.81,.98,p),nutrients:smooth(.6,.65,p)*(1-.85*smooth(.8,1,p)),
    orbit:smooth(.02,1,p),zoom:smooth(0,.2,p),finish:smooth(.88,.99,p)};
}
export function seeded(seed:number){let n=seed>>>0;return()=>{n=(Math.imul(n,1664525)+1013904223)>>>0;return n/4294967296;};}
export function dropAt(progress:number,index:number){
  const t=(progress-(.405+index*.009))/.065;
  return {t,fall:t>=0&&t<.82,splash:t>=.82&&t<=1.15,y:2.7*(1-clamp(t/.82))+.09,splashScale:clamp((t-.82)/.33)};
}
