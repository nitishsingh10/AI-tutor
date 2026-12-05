import type { ReactNode } from 'react';

interface MarkdownContentProps { content: string; }

export default function MarkdownContent({ content }: MarkdownContentProps) {
  return <div className="markdown-content">{renderBlocks(content)}</div>;
}

function renderBlocks(source: string): ReactNode[] {
  const lines = source.replaceAll('\r\n', '\n').split('\n');
  const blocks: ReactNode[] = [];
  let paragraph: string[] = [];
  let listItems: string[] = [];
  let listType: 'ordered' | 'unordered' | null = null;
  let codeLines: string[] | null = null;
  let codeLanguage = '';

  const flushParagraph = () => {
    if (!paragraph.length) return;
    blocks.push(<p key={`p-${blocks.length}`}>{renderInline(paragraph.join(' '))}</p>);
    paragraph = [];
  };
  const flushList = () => {
    if (!listItems.length || !listType) return;
    const items = listItems.map((item, index) => <li key={`${blocks.length}-${index}`}>{renderInline(item)}</li>);
    blocks.push(listType === 'ordered' ? <ol key={`ol-${blocks.length}`}>{items}</ol> : <ul key={`ul-${blocks.length}`}>{items}</ul>);
    listItems = [];
    listType = null;
  };
  const flushText = () => { flushParagraph(); flushList(); };

  for (let index = 0; index < lines.length; index += 1) {
    const line = lines[index];
    if (codeLines) {
      if (/^\s*```/.test(line)) {
        blocks.push(<pre className="markdown-code" key={`code-${blocks.length}`} tabIndex={0} aria-label={`${codeLanguage || 'Code'} snippet`}><code data-language={codeLanguage || undefined}>{codeLines.join('\n')}</code></pre>);
        codeLines = null;
        codeLanguage = '';
      } else codeLines.push(line);
      continue;
    }

    const fence = line.match(/^\s*```\s*([\w+-]*)\s*$/);
    if (fence) {
      flushText();
      codeLines = [];
      codeLanguage = fence[1];
      continue;
    }

    if (!line.trim()) {
      flushText();
      continue;
    }

    const tableSeparator = index + 1 < lines.length && /^\s*\|?\s*:?-{3,}/.test(lines[index + 1]);
    if (line.includes('|') && tableSeparator) {
      flushText();
      const headers = tableCells(line);
      index += 1;
      const rows: string[][] = [];
      while (index + 1 < lines.length && lines[index + 1].includes('|') && lines[index + 1].trim()) {
        rows.push(tableCells(lines[index + 1]));
        index += 1;
      }
      blocks.push(<div className="markdown-table-wrap" key={`table-${blocks.length}`} tabIndex={0} role="region" aria-label="Markdown comparison table"><table><thead><tr>{headers.map((cell, cellIndex) => <th scope="col" key={cellIndex}>{renderInline(cell)}</th>)}</tr></thead><tbody>{rows.map((row, rowIndex) => <tr key={rowIndex}>{headers.map((_, cellIndex) => <td key={cellIndex}>{renderInline(row[cellIndex] ?? '')}</td>)}</tr>)}</tbody></table></div>);
      continue;
    }

    const heading = line.match(/^\s*(#{1,3})\s+(.+)$/);
    if (heading) {
      flushText();
      const Tag = heading[1].length === 1 ? 'h3' : heading[1].length === 2 ? 'h4' : 'h5';
      blocks.push(<Tag key={`h-${blocks.length}`}>{renderInline(heading[2])}</Tag>);
      continue;
    }

    const quote = line.match(/^\s*>\s?(.*)$/);
    if (quote) {
      flushText();
      blocks.push(<blockquote key={`quote-${blocks.length}`}>{renderInline(quote[1])}</blockquote>);
      continue;
    }

    const list = line.match(/^\s*(?:([-*+])|(\d+\.))\s+(.+)$/);
    if (list) {
      flushParagraph();
      const nextType = list[2] ? 'ordered' : 'unordered';
      if (listType && listType !== nextType) flushList();
      listType = nextType;
      listItems.push(list[3]);
      continue;
    }

    flushList();
    paragraph.push(line.trim());
  }

  if (codeLines) blocks.push(<pre className="markdown-code" key={`code-${blocks.length}`} tabIndex={0} aria-label={`${codeLanguage || 'Code'} snippet`}><code data-language={codeLanguage || undefined}>{codeLines.join('\n')}</code></pre>);
  flushText();
  return blocks;
}

function tableCells(line: string): string[] {
  return line.trim().replace(/^\|/, '').replace(/\|$/, '').split('|').map((cell) => cell.trim());
}

function renderInline(text: string): ReactNode[] {
  const tokenPattern = /(\*\*.+?\*\*|__.+?__|\*[^*]+?\*|_[^_]+?_|`[^`]+`|\[[^\]]+\]\(https?:\/\/[^)\s]+\))/g;
  return text.split(tokenPattern).filter(Boolean).map((token, index) => {
    if (token.startsWith('**') && token.endsWith('**')) return <strong key={index}>{token.slice(2, -2)}</strong>;
    if (token.startsWith('__') && token.endsWith('__')) return <strong key={index}>{token.slice(2, -2)}</strong>;
    if (token.startsWith('*') && token.endsWith('*')) return <em key={index}>{token.slice(1, -1)}</em>;
    if (token.startsWith('_') && token.endsWith('_')) return <em key={index}>{token.slice(1, -1)}</em>;
    if (token.startsWith('`') && token.endsWith('`')) return <code className="markdown-inline-code" key={index}>{token.slice(1, -1)}</code>;
    const link = token.match(/^\[([^\]]+)\]\((https?:\/\/[^)\s]+)\)$/);
    if (link) return <a href={link[2]} key={index} rel="noreferrer" target="_blank">{link[1]}<span className="sr-only"> (opens in a new tab)</span></a>;
    return token;
  });
}
