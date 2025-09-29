// frontend/src/components/ResultsView.js
import React from 'react';

// A small helper component for displaying a single document result
const DocumentResult = ({ result }) => (
  <div style={{ border: '1px solid #444', borderRadius: '8px', padding: '15px', margin: '10px 0', background: '#282c34', textAlign: 'left' }}>
    <p style={{ whiteSpace: 'pre-wrap', margin: 0 }}>{result.chunk}</p>
    <small style={{ color: '#61dafb', display: 'block', marginTop: '10px' }}>
      Source: {result.source}
    </small>
  </div>
);

const ResultsView = ({ result, isLoading, isCacheHit }) => {
  if (isLoading) {
    return <p>Loading...</p>;
  }

  if (!result) {
    return null; // Don't render anything if there's no result yet
  }

  return (
    <div className="results-view" style={{ marginTop: '20px' }}>
      <h4>
        Results (Query Type: {result.query_type})
        {isCacheHit && <span style={{ color: '#28a745', marginLeft: '10px' }}>(Cache Hit)</span>}
      </h4>
      
      {result.error && <p style={{ color: 'orange' }}>{result.error}</p>}

      {result.query_type && result.query_type.startsWith('sql') && (
        <pre style={{ background: '#282c34', padding: '10px', borderRadius: '5px', textAlign: 'left', maxHeight: '300px', overflowY: 'auto' }}>
          {JSON.stringify(result.data, null, 2)}
        </pre>
      )}

      {result.query_type === 'document' && result.data && result.data.map((res, index) => (
        <DocumentResult key={index} result={res} />
      ))}

      {result.query_type === 'document_qa' && result.data && (
        <div style={{ border: '1px solid #444', borderRadius: '8px', padding: '15px', margin: '10px 0', background: '#1f2430', textAlign: 'left' }}>
          <h5 style={{ marginTop: 0 }}>Answer</h5>
          <p style={{ whiteSpace: 'pre-wrap', margin: 0 }}>{result.data[0].answer}</p>
        </div>
      )}
      
      {result.query_type === 'hybrid' && (
        <div>
          <h5>Database Results:</h5>
          {result.sql_data ? (
            <pre style={{ background: '#282c34', padding: '10px', borderRadius: '5px', textAlign: 'left', maxHeight: '200px', overflowY: 'auto' }}>
              {JSON.stringify(result.sql_data, null, 2)}
            </pre>
          ) : <p>No database results.</p>}
          
          <h5 style={{marginTop: '20px'}}>Document Results:</h5>
          {result.doc_data && result.doc_data.length > 0 ? result.doc_data.map((res, index) => (
        
            <DocumentResult key={index} result={res} />
          )) : <p>No relevant documents found.</p>}
        </div>
      )}
    </div>
  );
};

export default ResultsView;