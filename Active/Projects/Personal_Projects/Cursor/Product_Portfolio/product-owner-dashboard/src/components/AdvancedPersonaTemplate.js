import React, { useState, useEffect } from 'react';
import { motion } from 'framer-motion';
import { Card, CardContent, CardHeader, TextField, Button } from '@mui/material';
import { Add as AddIcon, Remove as RemoveIcon, Save as SaveIcon, CloudDownload as CloudDownloadIcon } from '@mui/icons-material';

const AdvancedPersonaTemplate = () => {
  const [sections, setSections] = useState({
    information: { background: '', demographics: '', identifiers: '', quotes: '', influences: '', apps: '' },
    pains: [],
    gains: [],
    customerJobs: [],
    elevatorPitch: '',
    touchpoints: [],
    purchaseProcess: []
  });

  const [activeSection, setActiveSection] = useState('information');

  const handleInputChange = (section, field, value) => {
    setSections(prev => ({
      ...prev,
      [section]: typeof prev[section] === 'object' ? { ...prev[section], [field]: value } : value
    }));
  };

  const handleListChange = (section, index, value) => {
    setSections(prev => ({
      ...prev,
      [section]: prev[section].map((item, i) => i === index ? value : item)
    }));
  };

  const addListItem = (section) => {
    setSections(prev => ({
      ...prev,
      [section]: [...prev[section], '']
    }));
  };

  const removeListItem = (section, index) => {
    setSections(prev => ({
      ...prev,
      [section]: prev[section].filter((_, i) => i !== index)
    }));
  };

  const saveData = () => {
    localStorage.setItem('personaTemplate', JSON.stringify(sections));
    alert('Data saved successfully!');
  };

  const loadData = () => {
    const data = localStorage.getItem('personaTemplate');
    if (data) {
      setSections(JSON.parse(data));
      alert('Data loaded successfully!');
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const renderSection = (sectionName, fields) => (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.5 }}
    >
      <Card style={{ marginBottom: '1rem' }}>
        <CardHeader title={sectionName.charAt(0).toUpperCase() + sectionName.slice(1)} />
        <CardContent>
          {Object.entries(fields).map(([field, value]) => (
            <TextField
              key={field}
              label={field.charAt(0).toUpperCase() + field.slice(1)}
              value={value}
              onChange={(e) => handleInputChange(sectionName, field, e.target.value)}
              fullWidth
              margin="normal"
            />
          ))}
        </CardContent>
      </Card>
    </motion.div>
  );

  const renderListSection = (sectionName) => (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.5 }}
    >
      <Card style={{ marginBottom: '1rem' }}>
        <CardHeader 
          title={sectionName.charAt(0).toUpperCase() + sectionName.slice(1)}
          action={
            <Button onClick={() => addListItem(sectionName)} size="small">
              <AddIcon />
            </Button>
          }
        />
        <CardContent>
          {sections[sectionName].map((item, index) => (
            <div key={index} style={{ display: 'flex', alignItems: 'center', marginBottom: '0.5rem' }}>
              <TextField
                value={item}
                onChange={(e) => handleListChange(sectionName, index, e.target.value)}
                fullWidth
                margin="dense"
              />
              <Button onClick={() => removeListItem(sectionName, index)} size="small" color="secondary">
                <RemoveIcon />
              </Button>
            </div>
          ))}
        </CardContent>
      </Card>
    </motion.div>
  );

  return (
    <div style={{ padding: '1rem', maxWidth: '64rem', margin: '0 auto' }}>
      <motion.h1
        style={{ fontSize: '1.875rem', fontWeight: 'bold', marginBottom: '1.5rem', textAlign: 'center' }}
        initial={{ opacity: 0, y: -20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.5 }}
      >
        Advanced Persona Template
      </motion.h1>
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(300px, 1fr))', gap: '1rem' }}>
        <div>
          {renderSection('information', sections.information)}
          {renderListSection('pains')}
          {renderListSection('gains')}
        </div>
        <div>
          {renderListSection('customerJobs')}
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.5 }}
          >
            <Card style={{ marginBottom: '1rem' }}>
              <CardHeader title="Elevator Pitch" />
              <CardContent>
                <TextField
                  value={sections.elevatorPitch}
                  onChange={(e) => handleInputChange('elevatorPitch', '', e.target.value)}
                  fullWidth
                  multiline
                  rows={4}
                  margin="normal"
                />
              </CardContent>
            </Card>
          </motion.div>
          {renderListSection('touchpoints')}
          {renderListSection('purchaseProcess')}
        </div>
      </div>
      <div style={{ display: 'flex', justifyContent: 'center', marginTop: '1.5rem' }}>
        <Button onClick={saveData} startIcon={<SaveIcon />} variant="contained" style={{ marginRight: '0.5rem' }}>
          Save
        </Button>
        <Button onClick={loadData} startIcon={<CloudDownloadIcon />} variant="contained">
          Load
        </Button>
      </div>
    </div>
  );
};

export default AdvancedPersonaTemplate;