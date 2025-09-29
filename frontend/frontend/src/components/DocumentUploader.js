// frontend/src/components/DocumentUploader.js
import React, { useState } from 'react';
import axios from 'axios';

const DocumentUploader = () => {
  const [files, setFiles] = useState([]);
  const [status, setStatus] = useState('');
  const [isUploading, setIsUploading] = useState(false);

  const handleFileChange = (event) => {
    setFiles([...event.target.files]);
  };

  const handleUpload = async () => {
    if (files.length === 0) {
      setStatus('Please select files to upload.');
      return;
    }
    setIsUploading(true);
    setStatus('Uploading...');

    const formData = new FormData();
    files.forEach(file => {
      formData.append('files', file);
    });

    try {
      const response = await axios.post('http://127.0.0.1:8000/api/upload-documents', formData, {
        headers: {
          'Content-Type': 'multipart/form-data',
        },
      });
      const total = response?.data?.total_chunks;
      if (typeof total === 'number' && total > 0) {
        setStatus(`Success! Indexed ${total} chunk(s).`);
      } else {
        setStatus('Uploaded, but no chunks were indexed.');
      }
    } catch (error) {
      setStatus('Upload failed. Please check the server.');
    } finally {
      setIsUploading(false);
      setFiles([]);
    }
  };

  return (
    <div className="document-uploader" style={{ marginTop: '30px', border: '2px dashed #61dafb', padding: '20px', borderRadius: '8px' }}>
      <h3>Upload Documents</h3>
      <input type="file" multiple onChange={handleFileChange} disabled={isUploading} />
      <button onClick={handleUpload} disabled={isUploading || files.length === 0} style={{ marginTop: '10px' }}>
        {isUploading ? 'Processing...' : 'Upload & Process'}
      </button>
      {status && <p style={{ marginTop: '15px' }}>{status}</p>}
    </div>
  );
};

export default DocumentUploader;