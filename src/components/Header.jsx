import { Sparkles } from 'lucide-react';
import logo from '../assets/logo.svg';

export function HeroSection() {
  return (
    <div className="flex flex-col items-center mb-8 animate-fadeIn">
      <div className="flex items-center gap-3 mb-3">
        <div className="relative">
          <img 
            src={logo} 
            alt="ScrapyLy Logo" 
            className="w-16 h-16 dark:brightness-110 animate-pulse" 
          />
          <Sparkles className="w-6 h-6 text-yellow-400 dark:text-yellow-500 absolute -top-1 -right-1 animate-bounce" />
        </div>
        <h1 className="text-5xl font-bold bg-gradient-to-r from-blue-600 via-indigo-600 to-purple-600 dark:from-blue-400 dark:via-indigo-400 dark:to-purple-400 bg-clip-text text-transparent">
          Universal Web Scraper
        </h1>
      </div>
      <p className="text-gray-600 dark:text-gray-300 text-lg text-center max-w-2xl leading-relaxed">
        Extract structured data from any website. Handles both static and JavaScript-rendered
        content with intelligent section detection.
      </p>
    </div>
  );
}

