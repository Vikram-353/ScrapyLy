import re
from typing import Dict, Any, Set

class JSRenderingDetector:
    # Common indicators that content is JS-rendered
    JS_FRAMEWORKS = {
        'react', 'vue', 'angular', 'next.js', 'nuxt', 'gatsby',
        '__next', '__nuxt', 'ng-', 'data-reactroot', 'data-react-helmet'
    }
    
    PLACEHOLDER_PATTERNS = [
        r'loading\.{3}',
        r'please\s+enable\s+javascript',
        r'javascript\s+required',
        r'js\s+disabled',
        r'turn\s+on\s+javascript',
    ]
    
    # Tags that indicate dynamic content containers
    DYNAMIC_CONTAINERS = {'div', 'section', 'main', 'article'}
    
    def __init__(self, min_text_threshold: int = 3000, 
                 min_text_density: float = 0.15,
                 max_script_ratio: float = 0.7):
        self.min_text_threshold = min_text_threshold
        self.min_text_density = min_text_density
        self.max_script_ratio = max_script_ratio
    
    def should_use_js_rendering(self, result: Dict[str, Any]) -> bool:
        """
        Detect if website needs JavaScript rendering with multiple heuristics.
        
        Args:
            result: Dictionary containing parsed page data with keys:
                   - sections: list of content sections
                   - html: raw HTML (optional)
                   - scripts: list of script tags (optional)
        
        Returns:
            bool: True if JS rendering is likely needed
        """
        sections = result.get("sections", [])
        html = result.get("html", "")
        
        # Check 1: Empty or missing content
        if not sections:
            return True
        
        # Calculate text metrics
        total_text = sum(len(sec.get("content", {}).get("text", "")) 
                        for sec in sections)
        
        # Check 2: Insufficient text content
        if total_text < self.min_text_threshold:
            return True
        
        # Check 3: Analyze HTML structure (if available)
        if html:
            if self._has_js_framework_indicators(html):
                return True
            
            if self._has_placeholder_content(html):
                return True
            
            if self._has_poor_text_density(html, total_text):
                return True
            
            if self._has_excessive_scripts(html):
                return True
        
        # Check 4: Analyze section characteristics
        if self._has_empty_containers(sections):
            return True
        
        # Check 5: Suspicious content patterns
        if self._has_suspicious_patterns(sections):
            return True
        
        return False
    
    def _has_js_framework_indicators(self, html: str) -> bool:
        """Check for JS framework signatures."""
        html_lower = html.lower()
        return any(indicator in html_lower for indicator in self.JS_FRAMEWORKS)
    
    def _has_placeholder_content(self, html: str) -> bool:
        """Check for common loading/JS-required messages."""
        html_lower = html.lower()
        return any(re.search(pattern, html_lower, re.IGNORECASE) 
                  for pattern in self.PLACEHOLDER_PATTERNS)
    
    def _has_poor_text_density(self, html: str, text_length: int) -> bool:
        """Check if text density is suspiciously low."""
        html_length = len(html)
        if html_length == 0:
            return True
        
        text_density = text_length / html_length
        return text_density < self.min_text_density
    
    def _has_excessive_scripts(self, html: str) -> bool:
        """Check if page is mostly scripts (common in SPAs)."""
        script_content = re.findall(r'<script[^>]*>.*?</script>', 
                                   html, re.DOTALL | re.IGNORECASE)
        script_length = sum(len(s) for s in script_content)
        
        if len(html) == 0:
            return False
        
        script_ratio = script_length / len(html)
        return script_ratio > self.max_script_ratio
    
    def _has_empty_containers(self, sections: list) -> bool:
        """Check for many empty content containers."""
        if not sections:
            return True
        
        empty_sections = sum(1 for sec in sections 
                           if len(sec.get("content", {}).get("text", "")) < 50)
        
        empty_ratio = empty_sections / len(sections)
        return empty_ratio > 0.7  # More than 70% empty
    
    def _has_suspicious_patterns(self, sections: list) -> bool:
        """Check for patterns indicating JS-rendered content."""
        all_text = " ".join(
            sec.get("content", {}).get("text", "") 
            for sec in sections
        ).lower()
        
        # Check for loading indicators
        loading_keywords = ['loading', 'please wait', 'fetching']
        if any(keyword in all_text for keyword in loading_keywords):
            if len(all_text) < 1000:  # Short text with loading message
                return True
        
        # Check for repetitive placeholder text
        words = all_text.split()
        if len(words) > 0:
            unique_ratio = len(set(words)) / len(words)
            if unique_ratio < 0.3:  # Less than 30% unique words (very repetitive)
                return True
        
        return False