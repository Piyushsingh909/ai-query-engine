// frontend/src/components/QueryPanel.js
import React, { useState } from 'react';
import axios from 'axios';
import ResultsView from './ResultsView'; // Import the new ResultsView component

const QueryPanel = ({ connectionString }) => {
  const [question, setQuestion] = useState('');
  const [result, setResult] = useState(null);
  const [error, setError] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [isCacheHit, setIsCacheHit] = useState(false);
  const [openAiKey, setOpenAiKey] = useState('');

  const handleQuery = async () => {
    if (!question) {
      setError('Please enter a question.');
      return;
    }
    setIsLoading(true);
    setResult(null);
    setError('');
    setIsCacheHit(false);

    try {
      const response = await axios.post('http://localhost:8000/api/query', {
        question: question,
        connection_string: connectionString,
        openai_api_key: openAiKey || undefined,
      }); 
      setResult(response.data);
      if (response.data.cache_hit) {
        setIsCacheHit(true);
      }
    } catch (err) {
      const apiMsg = err?.response?.data?.detail || 'An error occurred while querying.';
      setError(apiMsg);
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="query-panel" style={{ marginTop: '30px', width: '600px' }}>
      <h3>Ask a Question</h3>
      <input
        type="text"
        value={question}
        onChange={(e) => setQuestion(e.target.value)}
        placeholder="e.g., How many employees in Engineering?"
        className="input"
        onKeyDown={(e) => { if (e.key === 'Enter') handleQuery(); }}
        disabled={isLoading}
      />
      <input
        type="password"
        value={openAiKey}
        onChange={(e) => setOpenAiKey(e.target.value)}
        placeholder="OpenAI API Key (optional for doc answers)"
        style={{ width: '100%', padding: '8px', marginTop: '10px' }}
        disabled={isLoading}
      />
      <button className="btn" onClick={handleQuery} disabled={isLoading || !connectionString} style={{ marginTop: '10px' }}>
        {isLoading ? 'Thinking…' : 'Ask'}
      </button>
      
      {error && <p style={{ color: 'red' }}>{error}</p>}

      {/* This component now delegates all the display logic to ResultsView,
        passing the necessary data down as props.
      */}
      <ResultsView 
        isLoading={isLoading}
        result={result}
        isCacheHit={isCacheHit}
      />
    </div>
  );
};

export default QueryPanel;