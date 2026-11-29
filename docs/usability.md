# Website usability and page identity

| Area | Main job | Visual identity | How to reach it |
|---|---|---|---|
| Welcome | Explain the product through five 3D growth chapters | Warm soil, harvest light, studio diorama, side instruction card | `/` (always); Welcome from the chat navigation |
| Chat assistant | Ask questions and read source-backed guidance | Cream conversation surface, sage farm panel, small animated garden | `/chat`; final intro button or Chat assistant |
| Research lab | Inspect graph coverage, compare models and test rules | Sage sidebar, cream report cards, labelled tools and scoped evidence | `/explorer#graph`; Research lab |

The intro is a self-contained full-screen story, with no shared navigation or footer. Its chat button
appears only in the final chapter. Chat uses a persistent desktop sidebar or a mobile menu; research uses the same sidebar destinations
and active-page markers. The research
workspace has its own title/badge and a link back to the farmer-facing conversation. Its tabs support
Up/Down, Left/Right, Home/End, roving focus and labelled panels. Research data loading does not delay tab access.

The chat page has one primary heading, a conversation heading and an optional farm-details panel.
User questions, assistant results, follow-up questions, sources and technical reasoning use different
labels and surfaces. Citation buttons say **Source E1** and have descriptive accessible names. Source
records sit in a warm reading panel; machine statuses and the RDF download sit under technical details.
Status labels describe evidence coverage in plain language without claiming a confirmed diagnosis.

Core reading text is 14–16px, with generous line height and bounded line lengths. Mobile text fields
use 16px. Main controls have 44px or larger targets. Focus outlines, underlined source links and text
labels supplement color. Regression tests check critical text tokens above 4.5:1 against the cream and
source surfaces, plus focus-ring distinction. Other decorative/legacy colors have not had a complete
pixel-level contrast audit.

Mobile Enter inserts a line break; the Send button submits. Desktop Enter submits and Shift+Enter
inserts a line break, with visible keyboard guidance. A screen-reader status announces answer readiness.
New replies open at their beginning rather than scrolling past their content. Clearing a conversation
requires a second explicit action, with keyboard focus placed on Keep conversation first.

The mobile intro uses a full-viewport grid to separate scene, instructions and compact controls, with concise chapter text.
Native scrolling is preserved. Ambient motion can be paused; reduced-motion preferences use manual
chapters and static 3D. The chat garden stays beside the heading and has a separate pause control.

Automated checks cover page isolation/navigation, keyboard tabs, confirmation/cancellation, question
entry, source disclosure, evidence wording, reading-palette contrast and existing 3D/session behavior.
Browser visual inspection, text zoom/reflow, screen-reader testing and real-device ergonomics remain
unverified because the computer-use browser host is unavailable. User testing with farmers is still
needed to establish that labels and flows are understandable in practice.


The chat occupies the viewport with an independently scrolling transcript and a bottom composer.
Its sidebar clearly links to Home & introduction. On mobile, the native modal menu traps focus while
open; Close and Escape return focus to Menu. Farm details are optional and do not take permanent
conversation width. Switching between farm details and chat preserves a question draft.

The research overview separates live knowledge counts from saved validation and experiment reports.
Its mobile menu supports Close, Escape and focus restoration; selecting a tool focuses its heading.
Missing reports are labelled, prediction scores stay separate from verified advisory facts, and
automatic model scores retain their human-review limitations. Tables scroll within their own region.

Crop check tools are collapsible. Farmers can inspect present/absent/unknown observations, start or resume an investigation, and select reply language. Symptom questions expose Yes/No/Not sure or their Roman Urdu/Urdu equivalents; only current applicable actions stay enabled. Tomato/potato photos require explicit submission after selection and support a preview and removal. Original source evidence stays English where untranslated. Native Chrome verified a Roman Urdu diagnostic question and a negative follow-up; mobile and field ergonomics remain unverified.


On 29 November, native Chrome checks verified the repaired desktop and emulated 440×956 chat: long responses scroll within the transcript while the composer stays visible; mobile navigation opens/closes, follow-up questions submit, and source records expand. Regression checks protect the workspace sizing boundaries. Earlier browser-unavailable notes remain applicable to the untested research visual layout and physical-device/screen-reader work. Emulation does not establish Android performance or on-screen keyboard behavior.
