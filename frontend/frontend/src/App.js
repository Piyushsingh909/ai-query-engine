<<<<<<< HEAD
// frontend/src/App.js
import QueryPanel from './components/QueryPanel';
import DocumentUploader from './components/DocumentUploader';
import React, { useState } from 'react';
import axios from 'axios';
import './App.css';


function App() {
  const [connectionString, setConnectionString] = useState('postgresql://user:password@localhost/company_db');
  const [schema, setSchema] = useState(null);
  const [error, setError] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [title] = useState('AI Query Engine');

  const handleConnect = async () => {
    setIsLoading(true);
    setError('');
    setSchema(null);
    try {
      const response = await axios.post('http://127.0.0.1:8000/api/connect-database', {
        connection_string: connectionString,
      });

      if (response.data.status === 'success') {
        setSchema(response.data);
      } else {
        setError(response.data.message);
      }
    } catch (err) {
      setError('Failed to connect to the backend API.');
    }
    setIsLoading(false);
  };

  return (
    <div className="App">
      <header className="App-header">
        <div className="card stack" style={{alignItems: 'stretch'}}>
          <div className="row" style={{justifyContent: 'space-between'}}>
            <h1 style={{margin: 0}}>{title}</h1>
            <span className="tag">Modern UI</span>
          </div>

          <div className="stack">
            <div className="label">Connect to Database</div>
            <div className="row" style={{gap: '12px'}}>
              <input className="input" type="text" value={connectionString} onChange={(e) => setConnectionString(e.target.value)} disabled={isLoading} />
              <button className="btn" onClick={handleConnect} disabled={isLoading}>
                {isLoading ? 'Connecting...' : 'Connect & Analyze'}
              </button>
            </div>
          </div>

          <div className="stack" style={{marginTop: '10px'}}>
            <DocumentUploader />
            <QueryPanel connectionString={connectionString} />
          </div>

          {error && <p style={{ color: 'salmon' }}>Error: {error}</p>}

          {schema && (
            <div className="results">
              <h3>Successfully Connected! Schema</h3>
              {Object.keys(schema.schema).length > 0 ? (
                Object.keys(schema.schema).map(tableName => (
                  <div key={tableName} className="card" style={{background: '#11131a'}}>
                    <h4 style={{ margin: 0, color: '#7ad7f0' }}>Table: {tableName}</h4>
                    <ul style={{ margin: '10px 0 0 0', paddingLeft: '20px', listStyleType: 'square' }}>
                      {schema.schema[tableName].map(column => (
                        <li key={column.name}>
                          <strong>{column.name}</strong> <span style={{color: '#9a9a9a'}}>({column.type})</span>
                        </li>
                      ))}
                    </ul>
                  </div>
                ))
              ) : (
                <p>No tables found in the database.</p>
              )}
            </div>
          )}
        </div>
=======
import logo from './logo.svg';
import './App.css';

function App() {
  return (
    <div className="App">
      <header className="App-header">
        <img src={logo} className="App-logo" alt="logo" />
        <p>
          Edit <code>src/App.js</code> and save to reload.
        </p>
        <a
          className="App-link"
          href="https://reactjs.org"
          target="_blank"
          rel="noopener noreferrer"
        >
          Learn React
        </a>
>>>>>>> 14dc0d5 (Initialize project using Create React App)
      </header>
    </div>
  );
}

<<<<<<< HEAD
export default App;
=======
export default App;
>>>>>>> 14dc0d5 (Initialize project using Create React App)
