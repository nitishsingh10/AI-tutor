import { useMemo, useState } from 'react';
import { ArrowRight, Layers, Plus, Search, Waypoints } from 'lucide-react';
import type { CatalogModule } from '../types';

type TopicCardModule = CatalogModule & {
  complexity?: string;
  preview_snippet?: string;
  learning_objective?: string;
};

interface TopicCardsGridProps {
  modules: TopicCardModule[];
  activeModuleId: string;
  onSelectModule: (moduleId: string) => void;
  onOpenCustom: () => void;
  disabled: boolean;
}

export function TopicCardsGrid({ modules, activeModuleId, onSelectModule, onOpenCustom, disabled }: TopicCardsGridProps) {
  const [query, setQuery] = useState('');
  const [selectedCategory, setSelectedCategory] = useState('All topics');
  const categories = useMemo(
    () => ['All topics', ...Array.from(new Set(modules.map((module) => module.category)))],
    [modules],
  );
  const filtered = useMemo(() => {
    const normalizedQuery = query.trim().toLowerCase();
    return modules.filter((module) => {
      const matchesCategory = selectedCategory === 'All topics' || module.category === selectedCategory;
      const searchable = `${module.title} ${module.category} ${module.learning_objective ?? ''} ${module.viz_type}`.toLowerCase();
      return matchesCategory && (!normalizedQuery || searchable.includes(normalizedQuery));
    });
  }, [modules, query, selectedCategory]);

  return (
    <section className="catalog-page" aria-label="DSA course topic catalog">
      <div className="page-heading">
        <span className="eyebrow"><Waypoints size={14} /> The curriculum</span>
        <h1>Interactive DSA Course Curriculum</h1>
        <p>Choose a concept to open a tutor-guided lesson with an execution trace.</p>
      </div>

      <div className="catalog-tools">
        <label className="search-field">
          <Search size={15} aria-hidden="true" />
          <input type="search" value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Search concepts" aria-label="Search DSA topics" />
        </label>
        <button type="button" className="button button-quiet" onClick={onOpenCustom} disabled={disabled}>
          <Plus size={14} /> Ask a custom question
        </button>
      </div>

      <div className="category-filters" aria-label="Filter by category">
        {categories.map((category) => (
          <button
            type="button"
            key={category}
            className={`filter-chip ${selectedCategory === category ? 'active' : ''}`}
            aria-pressed={selectedCategory === category}
            onClick={() => setSelectedCategory(category)}
          >
            {category}
          </button>
        ))}
      </div>

      {filtered.length ? (
        <div className="catalog-grid">
          {filtered.map((module) => {
            const isActive = activeModuleId === module.module_id;
            const isFeatured = module.module_id.includes('binary_search');
            return (
              <article className={`catalog-card ${isActive ? 'is-active' : ''}`} key={module.module_id}>
                <div>
                  <div className="catalog-meta">
                    <div className="catalog-meta-left">
                      <span className="catalog-count">{String(modules.indexOf(module) + 1).padStart(2, '0')}</span>
                      <span className="catalog-category">{module.category}</span>
                    </div>
                    <span className="catalog-difficulty">{module.difficulty}</span>
                  </div>
                  <h3>{module.title}</h3>
                  <p>{module.learning_objective || module.preview_snippet || 'Open a guided lesson for this concept.'}</p>
                  {module.preview_snippet && <div className="catalog-preview">{module.preview_snippet}</div>}
                </div>
                <div className="catalog-foot">
                  <span className="catalog-capability"><Layers size={12} /> {module.complexity || module.viz_type.replaceAll('_', ' ')}</span>
                  <button
                    type="button"
                    className={`button button-small ${isActive ? 'button-quiet' : 'button-outline'}`}
                    onClick={() => onSelectModule(module.module_id)}
                    disabled={disabled}
                  >
                    {isActive ? 'Open lesson' : isFeatured ? 'Featured lesson' : 'Start lesson'} <ArrowRight size={13} />
                  </button>
                </div>
              </article>
            );
          })}
          <article className="custom-topic-card">
            <div>
              <div className="topic-glyph"><Plus size={18} /></div>
              <h3>Bring your own problem</h3>
              <p>Start a guided session with a question you’re working through.</p>
            </div>
            <button type="button" className="button button-quiet button-small" onClick={onOpenCustom} disabled={disabled}>
              Write a question <ArrowRight size={13} />
            </button>
          </article>
        </div>
      ) : (
        <div className="no-results"><strong>No matching topics</strong>Try another search or category.</div>
      )}
    </section>
  );
}
