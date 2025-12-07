import { Github, Code, Heart, ExternalLink } from 'lucide-react';
import logo from '../assets/logo.svg';

export function Footer() {
  const currentYear = new Date().getFullYear();

  return (
    <footer className="w-full border-t border-gray-200 dark:border-gray-800 bg-white/50 dark:bg-gray-900/50 backdrop-blur-sm mt-auto">
      <div className="max-w-screen-xl mx-auto px-6 py-10">
        
        {/* TOP GRID */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-10 mb-10 text-center md:text-left">
          
          {/* About */}
          <div className="flex flex-col items-center md:items-start">
            <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-3 flex items-center gap-2">
              <Code className="w-5 h-5 text-blue-600 dark:text-blue-400" />
              About
            </h3>
            <p className="text-sm text-gray-600 dark:text-gray-400 leading-relaxed max-w-sm">
              A powerful web scraping tool that extracts structured data from any website,
              handling both static and JavaScript-rendered content.
            </p>
          </div>

          {/* Features */}
          <div className="flex flex-col items-center md:items-start">
            <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-3 flex items-center gap-2">
              <ExternalLink className="w-5 h-5 text-blue-600 dark:text-blue-400" />
              Features
            </h3>
            <ul className="space-y-2 text-sm text-gray-600 dark:text-gray-400">
              <li>• Static & Dynamic Content</li>
              <li>• Intelligent Section Detection</li>
              <li>• JSON Export</li>
              <li>• Dark Mode Support</li>
            </ul>
          </div>

          {/* Links */}
          <div className="flex flex-col items-center md:items-start">
            <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-3 flex items-center gap-2">
              <Github className="w-5 h-5 text-blue-600 dark:text-blue-400" />
              Links
            </h3>
            <ul className="space-y-2 text-sm text-center md:text-left">
              <li>
                <a
                  href="https://github.com/Vikram-353/ScrapyLy/blob/main/design_notes.md"
                  className="text-gray-600 dark:text-gray-400 hover:text-blue-600 dark:hover:text-blue-400 transition-colors"
                >
                  Documentation
                </a>
              </li>
              <li>
                <a
                  href="https://github.com/Vikram-353/ScrapyLy"
                  className="text-gray-600 dark:text-gray-400 hover:text-blue-600 dark:hover:text-blue-400 transition-colors"
                >
                  GitHub
                </a>
              </li>
              <li>
                <a
                  href="vikramranjan71122@gmail.com"
                  className="text-gray-600 dark:text-gray-400 hover:text-blue-600 dark:hover:text-blue-400 transition-colors"
                >
                  Support
                </a>
              </li>
            </ul>
          </div>
        </div>

        {/* BOTTOM SECTION */}
        <div className="border-t border-gray-200 dark:border-gray-800 pt-6 flex flex-col md:flex-row items-center justify-between text-center md:text-left gap-4">
          <div className="flex items-center gap-3">
            <img 
              src={logo} 
              alt="ScrapyLy Logo" 
              className="w-8 h-8 dark:brightness-110" 
            />
            <p className="text-sm text-gray-600 dark:text-gray-400 flex items-center gap-2">
              © {currentYear} ScrapyLy. Made with
              <Heart className="w-4 h-4 text-red-500 fill-red-500" /> for developers by <a href="https://github.com/Vikram-353" className="text-blue-600 dark:text-blue-400 hover:text-blue-600 dark:hover:text-blue-400 transition-colors">Vikram Ranjan</a>
            </p>
          </div>
          <p className="text-xs text-gray-500 dark:text-gray-500">
            Built with React, Vite & Tailwind CSS
          </p>
        </div>

      </div>
    </footer>
  );
}
