import { useState } from "react";
import {
  ChevronDown,
  ChevronRight,
  Download,
  AlertCircle,
  ExternalLink,
  Image as ImageIcon,
  Link as LinkIcon,
  FileText,
} from "lucide-react";

export function ResultsDisplay({ result }) {
  const [expandedSections, setExpandedSections] = useState(new Set());

  const toggleSection = (id) => {
    setExpandedSections((prev) => {
      const next = new Set(prev);
      if (next.has(id)) {
        next.delete(id);
      } else {
        next.add(id);
      }
      return next;
    });
  };

  const downloadJSON = () => {
    const dataStr = JSON.stringify(result, null, 2);
    const dataBlob = new Blob([dataStr], { type: "application/json" });
    const url = URL.createObjectURL(dataBlob);
    const link = document.createElement("a");
    link.href = url;
    link.download = `scrape-${new Date().getTime()}.json`;
    link.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="w-full max-w-6xl bg-white dark:bg-gray-800 rounded-xl shadow-2xl dark:shadow-gray-900/50 overflow-hidden border border-gray-200 dark:border-gray-700 animate-fadeIn">
      <div className="bg-gradient-to-r from-blue-600 via-blue-700 to-indigo-700 p-6 text-white">
        <div className="flex justify-between items-start flex-wrap gap-4">
          <div className="flex-1 min-w-0">
            <h2 className="text-3xl font-bold mb-2 truncate">
              {result.meta.title || "Untitled Page"}
            </h2>
            <div className="flex items-center gap-2 mb-2">
              <ExternalLink className="w-4 h-4 text-blue-200" />
              <p className="text-blue-100 text-sm truncate">{result.url}</p>
            </div>
            <div className="flex flex-wrap items-center gap-3 text-blue-200 text-xs">
              <span>
                Scraped at {new Date(result.scrapedAt).toLocaleString()}
              </span>
              {result.meta.strategy && (
                <span className="px-2 py-1 bg-blue-500 rounded-full">
                  Strategy: {result.meta.strategy}
                </span>
              )}
            </div>
          </div>
          <button
            onClick={downloadJSON}
            className="flex items-center gap-2 bg-white text-blue-600 px-5 py-2.5 rounded-lg hover:bg-blue-50 transition-all font-semibold shadow-lg hover:shadow-xl transform hover:scale-105 active:scale-100"
          >
            <Download className="w-4 h-4" />
            Download JSON
          </button>
        </div>
      </div>

      {result.errors.length > 0 && (
        <div className="p-4 bg-gradient-to-r from-yellow-50 to-amber-50 dark:from-yellow-900/20 dark:to-amber-900/20 border-b border-yellow-200 dark:border-yellow-800">
          <div className="flex items-start gap-3 text-yellow-800 dark:text-yellow-300">
            <AlertCircle className="w-5 h-5 flex-shrink-0 mt-0.5 text-yellow-600 dark:text-yellow-400" />
            <div className="flex-1">
              <p className="font-semibold mb-1">Warnings:</p>
              <div className="space-y-1">
                {result.errors.map((error, idx) => (
                  <p key={idx} className="text-sm">
                    <span className="font-medium">[{error.phase}]</span>{" "}
                    {error.message}
                  </p>
                ))}
              </div>
            </div>
          </div>
        </div>
      )}

      <div className="p-6">
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-6">
          <div className="bg-gradient-to-br from-blue-50 to-indigo-50 dark:from-blue-900/20 dark:to-indigo-900/20 p-5 rounded-xl border border-blue-100 dark:border-blue-800 shadow-sm">
            <div className="flex items-center gap-2 mb-2">
              <FileText className="w-5 h-5 text-blue-600 dark:text-blue-400" />
              <p className="text-gray-600 dark:text-gray-300 text-sm font-medium">
                Sections Found
              </p>
            </div>
            <p className="text-3xl font-bold text-gray-900 dark:text-gray-100">
              {result.sections.length}
            </p>
          </div>
          <div className="bg-gradient-to-br from-green-50 to-emerald-50 dark:from-green-900/20 dark:to-emerald-900/20 p-5 rounded-xl border border-green-100 dark:border-green-800 shadow-sm">
            <div className="flex items-center gap-2 mb-2">
              <LinkIcon className="w-5 h-5 text-green-600 dark:text-green-400" />
              <p className="text-gray-600 dark:text-gray-300 text-sm font-medium">
                Interactions
              </p>
            </div>
            <p className="text-sm text-gray-900 dark:text-gray-100 font-semibold">
              {result.interactions.clicks.length} clicks,{" "}
              {result.interactions.scrolls} scrolls,
              {Array.isArray(result.interactions.pages) &&
                result.interactions.pages.length > 0 && (
                  <ul className="text-xs mt-1 text-gray-500 dark:text-gray-400 space-y-1">
                    {result.interactions.pages.map((p, i) => (
                      <li key={i} className="truncate">
                        • {p}
                      </li>
                    ))}
                  </ul>
                )}
            </p>
          </div>
          <div className="bg-gradient-to-br from-purple-50 to-pink-50 dark:from-purple-900/20 dark:to-pink-900/20 p-5 rounded-xl border border-purple-100 dark:border-purple-800 shadow-sm">
            <div className="flex items-center gap-2 mb-2">
              <ImageIcon className="w-5 h-5 text-purple-600 dark:text-purple-400" />
              <p className="text-gray-600 dark:text-gray-300 text-sm font-medium">
                Total Images
              </p>
            </div>
            <p className="text-3xl font-bold text-gray-900 dark:text-gray-100">
              {result.sections.reduce(
                (acc, section) => acc + section.content.images.length,
                0
              )}
            </p>
          </div>
        </div>

        <h3 className="text-xl font-bold mb-4 text-gray-800 dark:text-gray-200 flex items-center gap-2">
          <FileText className="w-5 h-5" />
          Sections
        </h3>
        <div className="space-y-3">
          {result.sections.map((section) => {
            const isExpanded = expandedSections.has(section.id);
            return (
              <div
                key={section.id}
                className="border-2 border-gray-200 dark:border-gray-700 rounded-xl overflow-hidden hover:border-blue-300 dark:hover:border-blue-600 transition-all shadow-sm hover:shadow-md"
              >
                <button
                  onClick={() => toggleSection(section.id)}
                  className="w-full flex items-center justify-between p-5 hover:bg-gray-50 dark:hover:bg-gray-700/50 transition-colors"
                >
                  <div className="flex items-center gap-4 flex-1 min-w-0">
                    <div className="flex-shrink-0">
                      {isExpanded ? (
                        <ChevronDown className="w-5 h-5 text-blue-600 dark:text-blue-400" />
                      ) : (
                        <ChevronRight className="w-5 h-5 text-gray-400 dark:text-gray-500" />
                      )}
                    </div>
                    <div className="text-left flex-1 min-w-0">
                      <p className="font-semibold text-gray-900 dark:text-gray-100 truncate">
                        {section.label}
                      </p>
                      <p className="text-sm text-gray-500 dark:text-gray-400 mt-1">
                        Type:{" "}
                        <span className="font-medium">{section.type}</span> •
                        ID:{" "}
                        <span className="font-mono text-xs">{section.id}</span>
                      </p>
                    </div>
                  </div>
                </button>

                {isExpanded && (
                  <div className="p-5 bg-gradient-to-br from-gray-50 to-gray-100 dark:from-gray-900/50 dark:to-gray-800/50 border-t-2 border-gray-200 dark:border-gray-700 animate-slideDown">
                    <div className="space-y-5">
                      {section.content.headings.length > 0 && (
                        <div className="bg-white dark:bg-gray-800 p-4 rounded-lg shadow-sm">
                          <p className="text-sm font-semibold text-gray-700 dark:text-gray-300 mb-3 flex items-center gap-2">
                            <FileText className="w-4 h-4" />
                            Headings ({section.content.headings.length}):
                          </p>
                          <ul className="list-disc list-inside text-sm text-gray-600 dark:text-gray-400 space-y-1">
                            {section.content.headings.map((heading, idx) => (
                              <li
                                key={idx}
                                className="hover:text-gray-900 dark:hover:text-gray-200 transition-colors"
                              >
                                {heading}
                              </li>
                            ))}
                          </ul>
                        </div>
                      )}

                      {section.content.text && (
                        <div className="bg-white dark:bg-gray-800 p-4 rounded-lg shadow-sm">
                          <p className="text-sm font-semibold text-gray-700 dark:text-gray-300 mb-3 flex items-center gap-2">
                            <FileText className="w-4 h-4" />
                            Text Content:
                          </p>
                          <p className="text-sm text-gray-600 dark:text-gray-400 leading-relaxed line-clamp-4">
                            {section.content.text.substring(0, 500)}
                            {section.content.text.length > 500 && (
                              <span className="text-blue-600 dark:text-blue-400 font-medium">
                                ... (truncated)
                              </span>
                            )}
                          </p>
                        </div>
                      )}

                      {section.content.links.length > 0 && (
                        <div className="bg-white dark:bg-gray-800 p-4 rounded-lg shadow-sm">
                          <p className="text-sm font-semibold text-gray-700 dark:text-gray-300 mb-3 flex items-center gap-2">
                            <LinkIcon className="w-4 h-4" />
                            Links ({section.content.links.length}):
                          </p>
                          <ul className="space-y-2 text-sm">
                            {section.content.links
                              .slice(0, 8)
                              .map((link, idx) => (
                                <li
                                  key={idx}
                                  className="flex items-center gap-2"
                                >
                                  <ExternalLink className="w-3 h-3 text-gray-400 dark:text-gray-500 flex-shrink-0" />
                                  <a
                                    href={link.href}
                                    target="_blank"
                                    rel="noopener noreferrer"
                                    className="text-blue-600 dark:text-blue-400 hover:text-blue-800 dark:hover:text-blue-300 hover:underline truncate"
                                  >
                                    {link.text || link.href}
                                  </a>
                                </li>
                              ))}
                            {section.content.links.length > 8 && (
                              <li className="text-gray-500 dark:text-gray-400 text-xs pt-1">
                                ... and {section.content.links.length - 8} more
                                links
                              </li>
                            )}
                          </ul>
                        </div>
                      )}

                      {section.content.images.length > 0 && (
                        <div className="bg-white dark:bg-gray-800 p-4 rounded-lg shadow-sm">
                          <p className="text-sm font-semibold text-gray-700 dark:text-gray-300 mb-3 flex items-center gap-2">
                            <ImageIcon className="w-4 h-4" />
                            Images ({section.content.images.length}):
                          </p>
                          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                            {section.content.images
                              .slice(0, 8)
                              .map((image, idx) => (
                                <div key={idx} className="relative group">
                                  <img
                                    src={image.src}
                                    alt={image.alt || `Image ${idx + 1}`}
                                    className="w-full h-24 object-cover rounded-lg border border-gray-200 dark:border-gray-700 group-hover:border-blue-400 dark:group-hover:border-blue-600 transition-all cursor-pointer"
                                    onError={(e) => {
                                      e.target.src =
                                        'data:image/svg+xml,%3Csvg xmlns="http://www.w3.org/2000/svg" width="100" height="100"%3E%3Crect fill="%23ddd" width="100" height="100"/%3E%3Ctext x="50%25" y="50%25" text-anchor="middle" dy=".3em" fill="%23999"%3EImage%3C/text%3E%3C/svg%3E';
                                    }}
                                  />
                                </div>
                              ))}
                          </div>
                          {section.content.images.length > 8 && (
                            <p className="text-gray-500 dark:text-gray-400 text-xs mt-2">
                              ... and {section.content.images.length - 8} more
                              images
                            </p>
                          )}
                        </div>
                      )}

                      <details className="text-sm bg-white dark:bg-gray-800 p-4 rounded-lg shadow-sm">
                        <summary className="cursor-pointer font-semibold text-gray-700 dark:text-gray-300 hover:text-gray-900 dark:hover:text-gray-100 transition-colors">
                          View Raw JSON
                        </summary>
                        <pre className="mt-3 p-4 bg-gray-900 text-gray-100 rounded-lg overflow-x-auto text-xs font-mono border border-gray-700">
                          {JSON.stringify(section, null, 2)}
                        </pre>
                      </details>

                      {section.rawHtml && section.rawHtml.length > 0 && (
                        <details className="text-sm bg-white dark:bg-gray-800 p-4 rounded-lg shadow-sm">
                          <summary className="cursor-pointer font-semibold text-gray-700 dark:text-gray-300 hover:text-gray-900 dark:hover:text-gray-100 transition-colors">
                            View HTML
                          </summary>
                          <div className="mt-3 p-4 bg-white dark:bg-gray-900 text-gray-900 dark:text-gray-100 rounded-lg overflow-x-auto text-xs font-mono border border-gray-200 dark:border-gray-700">
                            <div
                              dangerouslySetInnerHTML={{
                                __html: section.rawHtml,
                              }}
                            />
                          </div>
                        </details>
                      )}
                    </div>
                  </div>
                )}
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}
