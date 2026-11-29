/** Human-facing labels; original machine states remain in the technical trace. */
const statuses:Record<string,{label:string;description:string}>={
 complete:{label:'Evidence found',description:'The loaded records answer the requested checks. Read the source conditions and limitations.'},
 partial:{label:'Some evidence missing',description:'Useful evidence was found, but some details or requested checks are missing.'},
 insufficient:{label:'Not enough evidence',description:'There is not enough matching evidence for a recommendation.'},
 needs_clarification:{label:'More details needed',description:'Answer the follow-up questions to narrow the search.'},
};
export function answerStatus(status:string){return statuses[status]||{label:'Review the evidence',description:'Read the sources and limitations for this result.'};}
export function evidenceKind(kind:string){return ({explicit:'Stored source fact',inferred:'Connection derived by a rule',predicted:'Unverified prediction','source-text':'Source passage'} as Record<string,string>)[kind]||kind;}
