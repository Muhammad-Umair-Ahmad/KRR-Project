import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';
import App from './App';
import './styles.css';
import './usability.css';
import './intro.css';
import './workspace.css';
import './doctor.css';
createRoot(document.getElementById('root')!).render(<StrictMode><App/></StrictMode>);
