// Every section of the preview. Add or change a section here.
//   page:  a folder or file in this preview, shown in a frame
//   live:  a claude.ai artifact, shown live inside claude.ai and as a link elsewhere
//   build: a function in preview.js that draws the section
const VIEWS = [
  { id: 'home', name: 'Home', page: 'home/index.html', open: 'https://claude.ai/artifact/L3ebpi3nAW16ncB1tmG7mj' },
  { id: 'docs', name: 'Docs', page: 'design-system/index.html#d-start', open: 'https://claude.ai/artifact/BKwCCnfXeY8faQBv7gPai1' },
  { id: 'site', name: 'Published site', page: 'site/index.html#~benchmarks/', open: 'https://marinated-tofu.github.io/ClawBio/' },
  { id: 'skills', name: 'Skills', page: 'skills/index.html', open: 'https://claude.ai/artifact/4bo3jRqBRFHvbfdQg3ozyt' },
  { id: 'design-system', name: 'Design system', page: 'design-system/index.html', open: 'https://claude.ai/artifact/BKwCCnfXeY8faQBv7gPai1' },
  { id: 'figma', name: 'Figma', build: 'figma', open: 'https://www.figma.com/design/fjvWDSJ67s7u6oZMIdK1MO/Clawbio-Site' },
  { id: 'logo', name: 'Logo', build: 'logo', open: 'https://claude.ai/artifact/MYG4SfrSrT83oDC3ZirRwB' },
  { id: 'landing-header', name: 'Landing header', live: 'https://claude.ai/artifact/L3ebpi3nAW16ncB1tmG7mj', note: 'Four landing page headers on one canvas. Option C is the current pick.' },
  { id: 'case-study', name: 'Case study', live: 'https://claude.ai/artifact/E2b9GfPRCoTq7vTGTPyKaU', note: 'The redesign case study.' },
  { id: 'studies', name: 'Studies', build: 'studies', open: '' },
];
const STUDIES = [
  { id: 'map-styles', name: 'Skill map styles', live: 'https://claude.ai/artifact/NcuMszUqYeoK2jHbbJuv2c', note: 'Ways to draw the skill graph.' },
  { id: 'skills-web', name: 'Skills web', live: 'https://claude.ai/artifact/EFnhNpERNypDigrVc6FTgW', note: 'An earlier web of all the skills.' },
  { id: 'doctor-demos', name: 'Skill demos for doctors', live: 'https://claude.ai/artifact/Hn488qFtepPqs8a2qwwgHG', note: 'Skills played step by step on fictional patients.' },
  { id: 'doctor-visuals', name: 'Skill visuals for doctors', live: 'https://claude.ai/artifact/9WXqdy4a9WjwnsoCUZDHuD', note: 'First visual drafts for clinicians.' },
  { id: 'genomics', name: 'Genomics visuals', live: 'https://claude.ai/artifact/Xei4WgvPQM6o5p4bs4e8Nd', note: 'Twelve animated ASCII and halftone pieces.' },
  { id: 'skill-map', name: 'Skill map', live: 'https://claude.ai/artifact/2Yg7hWHrap8i5DxSqehDA1', note: 'How the skills connect.' },
  { id: 'skills-audit', name: 'Skills audit', live: 'https://claude.ai/artifact/KPi2BhSKQ6S3xoomHGsS5u', note: 'What each skill does and where it falls short.' },
  { id: 'case-doc', name: 'Case study document', live: 'https://claude.ai/artifact/Kx65zGn1ctHwqAUknVCAXE', note: 'The written version of the case study.' },
  { id: 'drug-plan', name: 'Drug interaction checker plan', live: 'https://claude.ai/artifact/CB5U7PdT7sSjiTMYHFzjVK', note: 'The plan for the hackathon skill.' },
];
