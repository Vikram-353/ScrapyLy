import { useState } from 'react';
import { ThemeProvider } from './contexts/ThemeContext';
import { NavigationHeader } from './components/NavigationHeader';
import { Footer } from './components/Footer';
import { ScraperForm } from './components/ScraperForm';
import { ResultsDisplay } from './components/ResultsDisplay';
import { HeroSection } from './components/Header';
import { ErrorDisplay } from './components/ErrorDisplay';
import { ExampleUrls } from './components/ExampleUrls';

function App() {
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);
  const [url, setUrl] = useState('');

  const handleScrape = async (urlToScrape) => {
    setLoading(true);
    setError(null);
    setResult(null);

    try {
      const response = await fetch('http://localhost:8000/scrape', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ url: urlToScrape }),
      });

      if (!response.ok) {
        throw new Error(`Failed to scrape: ${response.statusText}`);
      }

      const data = await response.json();
      setResult(data.result);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'An error occurred while scraping');
    } finally {
      setLoading(false);
    }
  };
  const handleReset = () => {
    setUrl('');
    setResult(null);
    setError(null);
    setLoading(false);
  };

  const handleDismissError = () => {
    setError(null);
  };

  return (
    <ThemeProvider>
      <div
        className="
        min-h-screen 
        bg-gradient-to-br from-white via-blue-50 to-indigo-50 
        dark:from-gray-900 dark:via-gray-900 dark:to-gray-800 
        flex flex-col
      "
      >
        <NavigationHeader />

        <main className="flex-1">
          <div className="container mx-auto px-4 py-8 md:py-12">
            <div className="flex flex-col items-center">
              <HeroSection />

              <ScraperForm
                onSubmit={handleScrape}
                loading={loading}
                url={url}
                setUrl={setUrl}
              />

              <div className="mt-4">
                <ExampleUrls onUrlSelect={setUrl} />
              </div>
              <button
                onClick={handleReset}
                className="
                  mt-6 px-5 py-2 rounded-xl font-medium transition-all duration-300
                  bg-red-500/80 text-white shadow 
                  hover:bg-red-600 hover:shadow-lg active:scale-95

                  dark:bg-red-600 dark:hover:bg-red-700
                "
              >
                Reset
              </button>

              {!result && !loading && !error && " "}

              {error && <ErrorDisplay error={error} onDismiss={handleDismissError} />}

              {result && (
                <div className="mt-8 w-full flex justify-center animate-fadeIn">
                  <ResultsDisplay result={result} />
                </div>
              )}
            </div>
          </div>
        </main>

        <Footer />
      </div>
    </ThemeProvider>
  );
}

export default App;
