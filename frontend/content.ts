import { BookOpen, Building2, Clock3, FileText, Gavel, History, House, Landmark, MessageCircle, ScanLine, Settings, Sparkles } from 'lucide-react'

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

export const examples = [
  { icon: BookOpen, en: ['Access to education', 'My neighbour’s 10-year-old child cannot attend school because the family cannot afford it.'], kn: ['ಶಿಕ್ಷಣ ಪಡೆಯುವುದು', 'ನನ್ನ ನೆರೆಮನೆಯ 10 ವರ್ಷದ ಮಗುವಿಗೆ ಹಣದ ಕೊರತೆಯಿಂದ ಶಾಲೆಗೆ ಹೋಗಲು ಸಾಧ್ಯವಾಗುತ್ತಿಲ್ಲ.'] },
  { icon: Landmark, en: ['Land acquisition', 'The government is planning to acquire my family’s agricultural land. What protections apply?'], kn: ['ಭೂಸ್ವಾಧೀನ', 'ಸರ್ಕಾರ ನಮ್ಮ ಕುಟುಂಬದ ಕೃಷಿ ಭೂಮಿಯನ್ನು ಸ್ವಾಧೀನಪಡಿಸಿಕೊಳ್ಳಲು ಯೋಜಿಸುತ್ತಿದೆ. ಯಾವ ರಕ್ಷಣೆಗಳು ಅನ್ವಯಿಸುತ್ತವೆ?'] },
  { icon: FileText, en: ['Unpaid wages', 'My employer has not paid my salary for three months.'], kn: ['ಬಾಕಿ ವೇತನ', 'ನನ್ನ ಉದ್ಯೋಗದಾತರು ಮೂರು ತಿಂಗಳಿಂದ ನನಗೆ ವೇತನ ಪಾವತಿಸಿಲ್ಲ.'] },
  { icon: Sparkles, en: ['Women in politics', 'My sister wants to participate in politics. Are there constitutional provisions supporting women’s representation?'], kn: ['ರಾಜಕೀಯದಲ್ಲಿ ಮಹಿಳೆಯರು', 'ನನ್ನ ಸಹೋದರಿ ರಾಜಕೀಯದಲ್ಲಿ ಭಾಗವಹಿಸಲು ಬಯಸುತ್ತಾರೆ. ಮಹಿಳಾ ಪ್ರಾತಿನಿಧ್ಯಕ್ಕೆ ಬೆಂಬಲ ನೀಡುವ ಸಂವಿಧಾನಿಕ ನಿಬಂಧನೆಗಳಿವೆಯೇ?'] },
] as const

export const copy = {
  en: {
    tagline: 'Understand your situation. Discover your constitutional rights.',
    intro: 'Describe what happened in your own words. AmendLens is being built to connect everyday situations to the Indian Constitution and its amendments.',
    describe: 'Describe your situation', placeholder: 'What happened, and what would you like to understand?',
    submit: 'Analyze scenario', submitting: 'Submitting…', examples: 'Try an example',
    unavailable: 'Legal analysis is unavailable until verified sources and the analysis pipeline are ready.',
    error: 'Could not reach the scenario service. Check the connection and try again.',
    planned: 'Coming in a later phase', evidence: 'Official evidence', evidenceText: 'Verified articles, amendment footnotes and legal sources will appear here when available.',
    education: 'For legal education and constitutional awareness.', neutrality: 'Nonpartisan by design', theme: 'Appearance', language: 'Language',
    light: 'Light', dark: 'Dark', voice: 'Voice input', upload: 'Attach document', skip: 'Skip to content', menu: 'Navigation',
    workspace: 'Constitutional Amendment Explorer', privacy: 'Scenario text is not saved by AmendLens.', settingsNote: 'Preferences are saved on this device.',
    voiceNotice: 'Voice input is planned. Type your scenario to get started.', uploadNotice: 'Document processing is planned. The app currently accepts typed scenarios.',
  },
  kn: {
    tagline: 'ನಿಮ್ಮ ಪರಿಸ್ಥಿತಿಯನ್ನು ಅರ್ಥಮಾಡಿಕೊಳ್ಳಿ. ನಿಮ್ಮ ಸಂವಿಧಾನಿಕ ಹಕ್ಕುಗಳನ್ನು ತಿಳಿಯಿರಿ.',
    intro: 'ಏನಾಯಿತು ಎಂಬುದನ್ನು ನಿಮ್ಮದೇ ಮಾತುಗಳಲ್ಲಿ ವಿವರಿಸಿ. ದೈನಂದಿನ ಸಂದರ್ಭಗಳನ್ನು ಭಾರತದ ಸಂವಿಧಾನ ಮತ್ತು ಅದರ ತಿದ್ದುಪಡಿಗಳಿಗೆ ಸಂಪರ್ಕಿಸಲು AmendLens ಅನ್ನು ನಿರ್ಮಿಸಲಾಗುತ್ತಿದೆ.',
    describe: 'ನಿಮ್ಮ ಪರಿಸ್ಥಿತಿಯನ್ನು ವಿವರಿಸಿ', placeholder: 'ಏನಾಯಿತು? ನೀವು ಏನನ್ನು ತಿಳಿಯಲು ಬಯಸುತ್ತೀರಿ?',
    submit: 'ಸನ್ನಿವೇಶವನ್ನು ವಿಶ್ಲೇಷಿಸಿ', submitting: 'ಸಲ್ಲಿಸಲಾಗುತ್ತಿದೆ…', examples: 'ಒಂದು ಉದಾಹರಣೆಯನ್ನು ಪ್ರಯತ್ನಿಸಿ',
    unavailable: 'ಪರಿಶೀಲಿಸಿದ ಮೂಲಗಳು ಮತ್ತು ವಿಶ್ಲೇಷಣಾ ವ್ಯವಸ್ಥೆ ಸಿದ್ಧವಾಗುವವರೆಗೆ ಕಾನೂನು ವಿಶ್ಲೇಷಣೆ ಲಭ್ಯವಿಲ್ಲ.',
    error: 'ಸನ್ನಿವೇಶ ಸೇವೆಯನ್ನು ಸಂಪರ್ಕಿಸಲು ಸಾಧ್ಯವಾಗಲಿಲ್ಲ. ಸಂಪರ್ಕವನ್ನು ಪರಿಶೀಲಿಸಿ ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ.',
    planned: 'ಮುಂದಿನ ಹಂತದಲ್ಲಿ ಲಭ್ಯವಾಗಲಿದೆ', evidence: 'ಅಧಿಕೃತ ಆಧಾರಗಳು', evidenceText: 'ಪರಿಶೀಲಿತ ಅನುಚ್ಛೇದಗಳು, ತಿದ್ದುಪಡಿ ಅಡಿಟಿಪ್ಪಣಿಗಳು ಮತ್ತು ಕಾನೂನು ಮೂಲಗಳು ಲಭ್ಯವಾದಾಗ ಇಲ್ಲಿ ಕಾಣಿಸುತ್ತವೆ.',
    education: 'ಕಾನೂನು ಶಿಕ್ಷಣ ಮತ್ತು ಸಂವಿಧಾನಿಕ ಜಾಗೃತಿಗಾಗಿ.', neutrality: 'ಪಕ್ಷಾತೀತ ವಿನ್ಯಾಸ', theme: 'ನೋಟ', language: 'ಭಾಷೆ',
    light: 'ಬೆಳಕು', dark: 'ಗಾಢ', voice: 'ಧ್ವನಿ ಇನ್‌ಪುಟ್', upload: 'ದಾಖಲೆ ಲಗತ್ತಿಸಿ', skip: 'ವಿಷಯಕ್ಕೆ ಹೋಗಿ', menu: 'ನ್ಯಾವಿಗೇಷನ್',
    workspace: 'ಸಂವಿಧಾನ ತಿದ್ದುಪಡಿ ಅನ್ವೇಷಕ', privacy: 'AmendLens ಸನ್ನಿವೇಶದ ಪಠ್ಯವನ್ನು ಉಳಿಸುವುದಿಲ್ಲ.', settingsNote: 'ಆದ್ಯತೆಗಳನ್ನು ಈ ಸಾಧನದಲ್ಲಿ ಉಳಿಸಲಾಗುತ್ತದೆ.',
    voiceNotice: 'ಧ್ವನಿ ಇನ್‌ಪುಟ್ ಮುಂದಿನ ಹಂತದಲ್ಲಿದೆ. ಈಗ ನಿಮ್ಮ ಸನ್ನಿವೇಶವನ್ನು ಟೈಪ್ ಮಾಡಿ.', uploadNotice: 'ದಾಖಲೆ ಸಂಸ್ಕರಣೆ ಮುಂದಿನ ಹಂತದಲ್ಲಿದೆ. ಸದ್ಯಕ್ಕೆ ಟೈಪ್ ಮಾಡಿದ ಸನ್ನಿವೇಶಗಳನ್ನು ಸ್ವೀಕರಿಸಲಾಗುತ್ತದೆ.',
  },
}
