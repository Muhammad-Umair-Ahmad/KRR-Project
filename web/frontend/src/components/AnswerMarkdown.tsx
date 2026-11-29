import Markdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import {safeSourceUrl} from '../lib/api';
import './AnswerMarkdown.css';

interface MarkdownNode {type:string;value?:string;url?:string;children?:MarkdownNode[]}

// Convert only citations present in this response into links in the Markdown tree.
// Leave code, existing links and unknown IDs alone.
function remarkEvidence({ids}:{ids:string[]}) {
  const known=new Set(ids);
  return (tree:MarkdownNode)=>{
    function visit(node:MarkdownNode) {
      if(!node.children||['link','code','inlineCode','html'].includes(node.type))return;
      node.children=node.children.flatMap(child=>{
        if(child.type!=='text'){visit(child);return [child];}
        const text=child.value||'';const parts:MarkdownNode[]=[];let cursor=0;
        for(const match of text.matchAll(/\[(E\d+)\]/g)) {
          if(!known.has(match[1]))continue;
          const start=match.index!;
          if(start>cursor)parts.push({type:'text',value:text.slice(cursor,start)});
          parts.push({type:'link',url:`#evidence-${match[1]}`,children:[{type:'text',value:match[1]}]});
          cursor=start+match[0].length;
        }
        if(!parts.length)return [child];
        if(cursor<text.length)parts.push({type:'text',value:text.slice(cursor)});
        return parts;
      });
    }
    visit(tree);
  };
}

export default function AnswerMarkdown({text,evidenceIds=[],onCitation,language}:{text:string;evidenceIds?:string[];onCitation?:(id:string)=>void;language?:string}) {
  return <div className="markdown-answer" lang={language} dir={language==='ur'?'rtl':'ltr'}>
    <Markdown skipHtml remarkPlugins={[remarkGfm,[remarkEvidence,{ids:evidenceIds}]]} components={{
      h1:({children})=><h4>{children}</h4>,h2:({children})=><h4>{children}</h4>,h3:({children})=><h5>{children}</h5>,
      a:({href,children})=>{
        const id=href?.startsWith('#evidence-')?href.slice('#evidence-'.length):'';
        if(id&&evidenceIds.includes(id)&&onCitation)return <button type="button" className="citation" title={`Read source ${id}`} aria-label={`Read source ${id}`} onClick={()=>onCitation(id)}>Source {id}</button>;
        const url=safeSourceUrl(href);
        return url?<a href={url} target="_blank" rel="noopener noreferrer">{children}</a>:<span>{children}</span>;
      },
      img:({alt})=><span>{alt||'Image reference'}</span>,
      table:({children})=><div className="markdown-table" role="region" aria-label="Scrollable response table" tabIndex={0}><table>{children}</table></div>,
    }}>{text}</Markdown>
  </div>;
}
