import { ExternalLink, Sparkles } from 'lucide-react';

export function ExampleUrls({ onUrlSelect }) {
  const examples = [
    {
      type: 'Static',
      url: 'https://en.wikipedia.org/wiki/Artificial_intelligence',
      description: 'Traditional HTML content',
      color: 'blue',
    },
    {
      type: 'JS-rendered',
      url: 'https://vercel.com/',
      description: 'Dynamic JavaScript content',
      color: 'purple',
    },
    {
      type: 'Pagination',
      url: ' https://infinite-scroll.com/demo/full-page/',
      description: 'Multi-page content',
      color: 'green',
    },
  ];

  const colorClasses = {
    blue: 'from-blue-500 to-blue-600',
    purple: 'from-purple-500 to-purple-600',
    green: 'from-green-500 to-green-600',
  };

  return (
    <div className="mt-12 max-w-3xl w-full animate-fadeIn">
      <div className="flex items-center gap-2 mb-4 justify-center">
        <Sparkles className="w-5 h-5 text-yellow-500 dark:text-yellow-400" />
        <p className="text-gray-700 dark:text-gray-300 font-semibold text-lg">
          Try scraping these example URLs:
        </p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        {examples.map((example, idx) => (
          <div
            key={idx}
            onClick={() => onUrlSelect(example.url)}
            className="
              bg-white rounded-xl p-5 border border-gray-200
              transition-all duration-300 shadow-sm 
              hover:shadow-[0_6px_20px_rgba(0,0,0,0.08)]
              hover:-translate-y-1 cursor-pointer

              dark:bg-gray-800 dark:border-gray-700 dark:hover:border-blue-600 
              dark:hover:shadow-lg dark:hover:-translate-y-0
            "
          >
            <div className="flex items-center gap-2 mb-2">
              <div
                className={`w-3 h-3 rounded-full bg-gradient-to-r ${colorClasses[example.color]}`}
              ></div>
              <span className="font-semibold text-gray-900 dark:text-gray-100 text-md">
                {example.type}
              </span>
            </div>
            <p className="text-sm text-gray-500 dark:text-gray-400 mb-3">
              {example.description}
            </p>
            <div className="flex items-center gap-2 text-xs text-gray-600 dark:text-gray-400 break-all">
              <ExternalLink className="w-3 h-3 flex-shrink-0 text-blue-500 dark:text-blue-400" />
              <span className="font-mono">{example.url}</span>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
