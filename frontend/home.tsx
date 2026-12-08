import { ArrowRight, BookOpen, CalendarDays, ChevronRight, Gavel, GraduationCap, Scale, ScrollText, ShieldCheck, UsersRound } from 'lucide-react'
import type { ReactNode } from 'react'
import { copy, mobile, navigation, type Language } from './content'

export const homeCopy = {
  en: {
    subtitle: 'Constitutional Amendment Explorer',
    hello: 'Hello!',
    intro: 'Explore the Constitution of India, its amendments and your rights.',
    question: 'Ask a constitutional question',
    placeholder: 'Ask a constitutional question…',
    suggestions: 'Try asking',
    explore: 'Explore the Constitution',
    footer: 'For constitutional awareness and education. This is not professional legal advice.',
  },
  kn: {
    subtitle: 'ಸಂವಿಧಾನ ತಿದ್ದುಪಡಿ ಅನ್ವೇಷಕ',
    hello: 'ನಮಸ್ಕಾರ!',
    intro: 'ಭಾರತದ ಸಂವಿಧಾನ, ಅದರ ತಿದ್ದುಪಡಿಗಳು ಮತ್ತು ನಿಮ್ಮ ಹಕ್ಕುಗಳನ್ನು ಅನ್ವೇಷಿಸಿ.',
    question: 'ಸಂವಿಧಾನದ ಬಗ್ಗೆ ಪ್ರಶ್ನೆ ಕೇಳಿ',
    placeholder: 'ಸಂವಿಧಾನದ ಬಗ್ಗೆ ಪ್ರಶ್ನೆ ಕೇಳಿ…',
    suggestions: 'ಹೀಗೆ ಕೇಳಿ',
    explore: 'ಸಂವಿಧಾನವನ್ನು ಅನ್ವೇಷಿಸಿ',
    footer: 'ಸಂವಿಧಾನದ ಅರಿವು ಮತ್ತು ಶಿಕ್ಷಣಕ್ಕಾಗಿ. ಇದು ವೃತ್ತಿಪರ ಕಾನೂನು ಸಲಹೆಯಲ್ಲ.',
  },
}

const suggestions = [
  { icon: GraduationCap, en: 'Which amendment introduced the Right to Education?',
    kn: 'ಶಿಕ್ಷಣದ ಹಕ್ಕನ್ನು ಯಾವ ತಿದ್ದುಪಡಿ ಪರಿಚಯಿಸಿತು?' },
  { icon: UsersRound, en: 'What is women’s reservation in the Lok Sabha?',
    kn: 'ಲೋಕಸಭೆಯಲ್ಲಿ ಮಹಿಳಾ ಮೀಸಲಾತಿ ಎಂದರೇನು?' },
  { icon: Scale, en: 'What are my fundamental rights?', kn: 'ನನ್ನ ಮೂಲಭೂತ ಹಕ್ಕುಗಳು ಯಾವುವು?' },
  { icon: ScrollText, en: 'What is the difference between Article 21 and Article 21A?',
    kn: 'ಅನುಚ್ಛೇದ 21 ಮತ್ತು 21A ನಡುವಿನ ವ್ಯತ್ಯಾಸವೇನು?' },
]

const features = [
  { route: navigation[3], icon: BookOpen,
    en: 'Read Articles, clauses and schedules.', kn: 'ಅನುಚ್ಛೇದಗಳು, ಖಂಡಗಳು ಮತ್ತು ಅನುಸೂಚಿಗಳನ್ನು ಓದಿ.' },
  { route: navigation[4], icon: Gavel,
    en: 'Find what changed and which amendment changed it.', kn: 'ಯಾವ ತಿದ್ದುಪಡಿಯಿಂದ ಏನು ಬದಲಾಯಿತು ಎಂದು ತಿಳಿಯಿರಿ.' },
  { route: navigation[5], icon: CalendarDays,
    en: 'Browse amendments in chronological order.', kn: 'ತಿದ್ದುಪಡಿಗಳನ್ನು ಕಾಲಕ್ರಮದಲ್ಲಿ ನೋಡಿ.' },
]

export function HomeScreen({ language, composer, pending, onSuggestion, onEvidence }: {
  language: Language
  composer: ReactNode
  pending: boolean
  onSuggestion: (question: string) => void
  onEvidence: () => void
}) {
  const t = homeCopy[language]
  return (
    <div className="home">
      <section className="home-hero" aria-labelledby="welcome">
        <div className="home-frame hero-inner">
          <div className="hero-copy">
            <h1 id="welcome">{t.hello}</h1>
            <p>{t.intro}</p>
          </div>
        </div>
      </section>
      <div className="home-frame home-content">
        {composer}
        <section aria-labelledby="suggested-questions">
          <h2 className="home-section-title" id="suggested-questions">{t.suggestions}</h2>
          <div className="suggestions">
            {suggestions.map(({ icon: Icon, ...question }) => (
              <button key={question.en} type="button" disabled={pending} onClick={() => onSuggestion(question[language])}>
                <span className="suggestion-icon"><Icon size={23} aria-hidden="true" /></span>
                <span>{question[language]}</span>
                <ChevronRight className="suggestion-arrow" size={16} aria-hidden="true" />
              </button>
            ))}
          </div>
        </section>
        <section aria-labelledby="featured-explorers">
          <h2 className="home-section-title" id="featured-explorers">{t.explore}</h2>
          <div className="features">
            {features.map(({ route, icon: Icon, ...description }) => (
              <a className={`feature feature-${route.id}`} key={route.id} href={`#${route.id}`}>
                <Icon size={27} aria-hidden="true" />
                <h3>{route[language]}</h3>
                <p>{description[language]}</p>
                <span className="feature-arrow"><ArrowRight size={15} aria-hidden="true" /></span>
              </a>
            ))}
          </div>
        </section>
        <footer className="home-footer">
          <button type="button" className="back-link" onClick={onEvidence}><ShieldCheck size={16} />{copy[language].evidence}</button>
          <p id="home-privacy">{mobile[language].privacy}</p>
          <p>{t.footer}</p>
        </footer>
      </div>
    </div>
  )
}
