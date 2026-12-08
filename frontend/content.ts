import { BookOpen, Building2, Clock3, FileText, Gavel, History, House, Landmark, MessageCircle, ScanLine, Settings } from 'lucide-react'

export type Language = 'en' | 'kn'
export const navigation = [
  { id: 'home', en: 'Home', kn: 'ಮುಖಪುಟ', icon: House },
  { id: 'scenario', en: 'Scenario Analyzer', kn: 'ಸನ್ನಿವೇಶ ವಿಶ್ಲೇಷಣೆ', icon: ScanLine },
  { id: 'ask', en: 'Ask AmendLens', kn: 'AmendLens ಅನ್ನು ಕೇಳಿ', icon: MessageCircle },
  { id: 'articles', en: 'Article Explorer', kn: 'ಅನುಚ್ಛೇದ ಅನ್ವೇಷಣೆ', icon: BookOpen },
  { id: 'amendments', en: 'Amendment Explorer', kn: 'ತಿದ್ದುಪಡಿ ಅನ್ವೇಷಣೆ', icon: Landmark },
  { id: 'timeline', en: 'Amendment Timeline', kn: 'ತಿದ್ದುಪಡಿ ಕಾಲರೇಖೆ', icon: Clock3 },
  { id: 'laws', en: 'Law Explorer', kn: 'ಕಾನೂನು ಅನ್ವೇಷಣೆ', icon: Building2 },
  { id: 'judgments', en: 'Judgment Explorer', kn: 'ತೀರ್ಪುಗಳ ಅನ್ವೇಷಣೆ', icon: Gavel },
  { id: 'documents', en: 'Document Analyzer', kn: 'ದಾಖಲೆ ವಿಶ್ಲೇಷಣೆ', icon: FileText },
  { id: 'history', en: 'History', kn: 'ಇತಿಹಾಸ', icon: History },
  { id: 'settings', en: 'Settings', kn: 'ಸೆಟ್ಟಿಂಗ್‌ಗಳು', icon: Settings },
] as const

export const copy = {
  en: {
    describe: 'Describe your situation', placeholder: 'What happened, and what would you like to understand?',
    submit: 'Analyze scenario', submitting: 'Submitting…', examples: 'Try an example',
    unavailable: 'Full legal analysis is not available yet. Find official documents in Explore.',
    error: 'Could not reach the scenario service. Check the connection and try again.',
    planned: 'Coming in a later phase', evidence: 'Official evidence', evidenceText: 'Verified articles, amendment footnotes and legal sources will appear here when available.',
    education: 'For legal education and constitutional awareness.', neutrality: 'Nonpartisan by design', theme: 'Appearance', language: 'Language',
    light: 'Light', dark: 'Dark', voice: 'Voice input', upload: 'Attach document', skip: 'Skip to content', menu: 'Navigation',
    privacy: 'Scenario text is not saved by AmendLens.', settingsNote: 'Preferences are saved on this device.',
    voiceNotice: 'Voice input is not available yet. You can type a question or describe a situation.', uploadNotice: 'Document processing is planned. The app currently accepts typed scenarios.',
  },
  kn: {
    describe: 'ನಿಮ್ಮ ಪರಿಸ್ಥಿತಿಯನ್ನು ವಿವರಿಸಿ', placeholder: 'ಏನಾಯಿತು? ನೀವು ಏನನ್ನು ತಿಳಿಯಲು ಬಯಸುತ್ತೀರಿ?',
    submit: 'ಸನ್ನಿವೇಶವನ್ನು ವಿಶ್ಲೇಷಿಸಿ', submitting: 'ಸಲ್ಲಿಸಲಾಗುತ್ತಿದೆ…', examples: 'ಒಂದು ಉದಾಹರಣೆಯನ್ನು ಪ್ರಯತ್ನಿಸಿ',
    unavailable: 'ಸಂಪೂರ್ಣ ಕಾನೂನು ವಿಶ್ಲೇಷಣೆ ಇನ್ನೂ ಲಭ್ಯವಿಲ್ಲ. ಅನ್ವೇಷಿಸಿ ವಿಭಾಗದಲ್ಲಿ ಅಧಿಕೃತ ದಾಖಲೆಗಳನ್ನು ನೋಡಿ.',
    error: 'ಸನ್ನಿವೇಶ ಸೇವೆಯನ್ನು ಸಂಪರ್ಕಿಸಲು ಸಾಧ್ಯವಾಗಲಿಲ್ಲ. ಸಂಪರ್ಕವನ್ನು ಪರಿಶೀಲಿಸಿ ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ.',
    planned: 'ಮುಂದಿನ ಹಂತದಲ್ಲಿ ಲಭ್ಯವಾಗಲಿದೆ', evidence: 'ಅಧಿಕೃತ ಆಧಾರಗಳು', evidenceText: 'ಪರಿಶೀಲಿತ ಅನುಚ್ಛೇದಗಳು, ತಿದ್ದುಪಡಿ ಅಡಿಟಿಪ್ಪಣಿಗಳು ಮತ್ತು ಕಾನೂನು ಮೂಲಗಳು ಲಭ್ಯವಾದಾಗ ಇಲ್ಲಿ ಕಾಣಿಸುತ್ತವೆ.',
    education: 'ಕಾನೂನು ಶಿಕ್ಷಣ ಮತ್ತು ಸಂವಿಧಾನಿಕ ಜಾಗೃತಿಗಾಗಿ.', neutrality: 'ಪಕ್ಷಾತೀತ ವಿನ್ಯಾಸ', theme: 'ನೋಟ', language: 'ಭಾಷೆ',
    light: 'ಬೆಳಕು', dark: 'ಗಾಢ', voice: 'ಧ್ವನಿ ಇನ್‌ಪುಟ್', upload: 'ದಾಖಲೆ ಲಗತ್ತಿಸಿ', skip: 'ವಿಷಯಕ್ಕೆ ಹೋಗಿ', menu: 'ನ್ಯಾವಿಗೇಷನ್',
    privacy: 'AmendLens ಸನ್ನಿವೇಶದ ಪಠ್ಯವನ್ನು ಉಳಿಸುವುದಿಲ್ಲ.', settingsNote: 'ಆದ್ಯತೆಗಳನ್ನು ಈ ಸಾಧನದಲ್ಲಿ ಉಳಿಸಲಾಗುತ್ತದೆ.',
    voiceNotice: 'ಧ್ವನಿ ಇನ್‌ಪುಟ್ ಇನ್ನೂ ಲಭ್ಯವಿಲ್ಲ. ನೀವು ಪ್ರಶ್ನೆಯನ್ನು ಟೈಪ್ ಮಾಡಬಹುದು ಅಥವಾ ಪರಿಸ್ಥಿತಿಯನ್ನು ವಿವರಿಸಬಹುದು.', uploadNotice: 'ದಾಖಲೆ ಸಂಸ್ಕರಣೆ ಮುಂದಿನ ಹಂತದಲ್ಲಿದೆ. ಸದ್ಯಕ್ಕೆ ಟೈಪ್ ಮಾಡಿದ ಸನ್ನಿವೇಶಗಳನ್ನು ಸ್ವೀಕರಿಸಲಾಗುತ್ತದೆ.',
  },
}

export const explorerIds = ['articles', 'amendments', 'timeline', 'laws', 'judgments', 'documents'] as const

export const mobile = {
  en: {
    explore: 'Explore', ask: 'Ask AI', back: 'Back', close: 'Close',
    preview: 'Mobile preview', exitPreview: 'Exit mobile preview',
    askIntro: 'Describe a situation or ask a question about the Constitution.',
    question: 'Your message', messagePlaceholder: 'Ask about your situation…',
    you: 'You', service: 'AmendLens', nextMessage: 'Send message',
    scope: 'Each question is answered separately.',
    history: 'Questions stay in this tab. Select a question to return to its answer.',
    emptyHistory: 'Your submitted questions will appear here.',
    reuseQuestion: 'Use question in composer',
    privacy: 'Chat history stays in this tab. A few recent questions from this conversation are sent with each new question.',
    newConversation: 'New conversation',
    browse: 'Browse constitutional resources', exploreIntro: 'Find constitutional provisions, amendments, laws and judgments.',
    choose: 'Choose a document', selected: 'Selected on this device', clear: 'Clear selection',
    localFile: 'Select a PDF, DOCX or photo on this device. Uploads and document analysis are planned.',
    evidenceKinds: ['Constitutional articles', 'Amendment history', 'Applicable laws', 'Relevant judgments', 'Practical guidance', 'Official citations'],
  },
  kn: {
    explore: 'ಅನ್ವೇಷಿಸಿ', ask: 'AI ಕೇಳಿ', back: 'ಹಿಂದಕ್ಕೆ', close: 'ಮುಚ್ಚಿ',
    preview: 'ಮೊಬೈಲ್ ಮುನ್ನೋಟ', exitPreview: 'ಮುನ್ನೋಟ ಮುಚ್ಚಿ',
    askIntro: 'ಒಂದು ಪರಿಸ್ಥಿತಿಯನ್ನು ವಿವರಿಸಿ ಅಥವಾ ಸಂವಿಧಾನದ ಬಗ್ಗೆ ಪ್ರಶ್ನೆ ಕೇಳಿ.',
    question: 'ನಿಮ್ಮ ಸಂದೇಶ', messagePlaceholder: 'ನಿಮ್ಮ ಪರಿಸ್ಥಿತಿಯ ಬಗ್ಗೆ ಕೇಳಿ…',
    you: 'ನೀವು', service: 'AmendLens', nextMessage: 'ಸಂದೇಶ ಕಳುಹಿಸಿ',
    scope: 'ಪ್ರತಿಯೊಂದು ಪ್ರಶ್ನೆಗೂ ಪ್ರತ್ಯೇಕವಾಗಿ ಉತ್ತರ ನೀಡಲಾಗುತ್ತದೆ.',
    history: 'ಪ್ರಶ್ನೆಗಳು ಈ ಟ್ಯಾಬ್‌ನಲ್ಲೇ ಉಳಿಯುತ್ತವೆ. ಉತ್ತರವನ್ನು ಮತ್ತೆ ನೋಡಲು ಪ್ರಶ್ನೆಯನ್ನು ಆಯ್ಕೆ ಮಾಡಿ.',
    emptyHistory: 'ನೀವು ಸಲ್ಲಿಸಿದ ಪ್ರಶ್ನೆಗಳು ಇಲ್ಲಿ ಕಾಣಿಸುತ್ತವೆ.',
    reuseQuestion: 'ಪ್ರಶ್ನೆಯನ್ನು ಮತ್ತೆ ಬರೆಯುವ ಜಾಗಕ್ಕೆ ಹಾಕಿ',
    privacy: 'ಚಾಟ್ ಇತಿಹಾಸ ಈ ಟ್ಯಾಬ್‌ನಲ್ಲೇ ಇರುತ್ತದೆ. ಪ್ರತಿ ಹೊಸ ಪ್ರಶ್ನೆಯ ಜೊತೆಗೆ ಈ ಸಂಭಾಷಣೆಯ ಇತ್ತೀಚಿನ ಕೆಲವು ಪ್ರಶ್ನೆಗಳನ್ನು ಕಳುಹಿಸಲಾಗುತ್ತದೆ.',
    newConversation: 'ಹೊಸ ಸಂಭಾಷಣೆ',
    browse: 'ಸಂವಿಧಾನಿಕ ಸಂಪನ್ಮೂಲಗಳನ್ನು ಅನ್ವೇಷಿಸಿ', exploreIntro: 'ಸಂವಿಧಾನದ ನಿಬಂಧನೆಗಳು, ತಿದ್ದುಪಡಿಗಳು, ಕಾನೂನುಗಳು ಮತ್ತು ತೀರ್ಪುಗಳನ್ನು ಹುಡುಕಿ.',
    choose: 'ದಾಖಲೆಯನ್ನು ಆಯ್ಕೆ ಮಾಡಿ', selected: 'ಈ ಸಾಧನದಲ್ಲಿ ಆಯ್ಕೆ ಮಾಡಲಾಗಿದೆ', clear: 'ಆಯ್ಕೆ ತೆರವುಗೊಳಿಸಿ',
    localFile: 'ಈ ಸಾಧನದಲ್ಲಿ PDF, DOCX ಅಥವಾ ಚಿತ್ರವನ್ನು ಆಯ್ಕೆ ಮಾಡಿ. ಅಪ್‌ಲೋಡ್ ಮತ್ತು ದಾಖಲೆ ವಿಶ್ಲೇಷಣೆ ಮುಂದಿನ ಹಂತದಲ್ಲಿವೆ.',
    evidenceKinds: ['ಸಂವಿಧಾನದ ಅನುಚ್ಛೇದಗಳು', 'ತಿದ್ದುಪಡಿ ಇತಿಹಾಸ', 'ಅನ್ವಯಿಸುವ ಕಾನೂನುಗಳು', 'ಸಂಬಂಧಿತ ತೀರ್ಪುಗಳು', 'ಪ್ರಾಯೋಗಿಕ ಮಾರ್ಗದರ್ಶನ', 'ಅಧಿಕೃತ ಉಲ್ಲೇಖಗಳು'],
  },
}
