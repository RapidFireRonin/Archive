import React, { useState, useEffect } from 'react';
import { ChakraProvider, Box, VStack, HStack, Heading, Text, Input, Select, Button, List, ListItem } from '@chakra-ui/react';
import { Line } from 'react-chartjs-2';
import { Chart as ChartJS, CategoryScale, LinearScale, PointElement, LineElement, Title, Tooltip, Legend } from 'chart.js';

ChartJS.register(CategoryScale, LinearScale, PointElement, LineElement, Title, Tooltip, Legend);

const MigraineTracker = () => {
  const [migraineEntries, setMigraineEntries] = useState([]);
  const [painLevel, setPainLevel] = useState('');
  const [painLocation, setPainLocation] = useState('');
  const [painType, setPainType] = useState('');
  const [additionalNotes, setAdditionalNotes] = useState('');

  useEffect(() => {
    const savedEntries = localStorage.getItem('migraineEntries');
    if (savedEntries) {
      setMigraineEntries(JSON.parse(savedEntries));
    }
  }, []);

  const addMigraineEntry = () => {
    if (painLevel && painLocation && painType) {
      const newEntry = {
        date: new Date().toLocaleString(),
        painLevel: parseInt(painLevel),
        painLocation,
        painType,
        additionalNotes
      };
      const updatedEntries = [...migraineEntries, newEntry];
      setMigraineEntries(updatedEntries);
      localStorage.setItem('migraineEntries', JSON.stringify(updatedEntries));
      resetForm();
    }
  };

  const resetForm = () => {
    setPainLevel('');
    setPainLocation('');
    setPainType('');
    setAdditionalNotes('');
  };

  const chartData = {
    labels: migraineEntries.map(entry => entry.date),
    datasets: [
      {
        label: 'Pain Level',
        data: migraineEntries.map(entry => entry.painLevel),
        borderColor: 'rgb(255, 99, 132)',
        backgroundColor: 'rgba(255, 99, 132, 0.5)',
      },
    ],
  };

  const chartOptions = {
    responsive: true,
    plugins: {
      legend: {
        position: 'top',
      },
      title: {
        display: true,
        text: 'Migraine Pain Level Over Time',
      },
    },
  };

  return (
    <ChakraProvider>
      <Box maxWidth="800px" margin="auto" padding={5}>
        <VStack spacing={4} align="stretch">
          <Heading as="h1" size="xl" textAlign="center">Migraine Tracker</Heading>
          
          <VStack spacing={3}>
            <HStack width="100%">
              <Select 
                placeholder="Pain Level (1-10)"
                value={painLevel}
                onChange={(e) => setPainLevel(e.target.value)}
              >
                {[...Array(10)].map((_, i) => (
                  <option key={i+1} value={i+1}>{i+1}</option>
                ))}
              </Select>
              <Input 
                placeholder="Pain Location"
                value={painLocation}
                onChange={(e) => setPainLocation(e.target.value)}
              />
            </HStack>
            <Select 
              placeholder="Type of Pain"
              value={painType}
              onChange={(e) => setPainType(e.target.value)}
            >
              <option value="Throbbing">Throbbing</option>
              <option value="Stabbing">Stabbing</option>
              <option value="Dull">Dull</option>
              <option value="Pressure">Pressure</option>
            </Select>
            <Input 
              placeholder="Additional Notes"
              value={additionalNotes}
              onChange={(e) => setAdditionalNotes(e.target.value)}
            />
            <Button colorScheme="blue" onClick={addMigraineEntry}>Add Migraine Entry</Button>
          </VStack>
          
          <Box height="300px">
            <Line options={chartOptions} data={chartData} />
          </Box>
          
          <Heading as="h2" size="lg">Migraine History</Heading>
          <List spacing={2}>
            {migraineEntries.map((entry, index) => (
              <ListItem key={index} borderWidth={1} borderRadius="md" p={2}>
                <Text><strong>Date:</strong> {entry.date}</Text>
                <Text><strong>Pain Level:</strong> {entry.painLevel}</Text>
                <Text><strong>Location:</strong> {entry.painLocation}</Text>
                <Text><strong>Type:</strong> {entry.painType}</Text>
                {entry.additionalNotes && <Text><strong>Notes:</strong> {entry.additionalNotes}</Text>}
              </ListItem>
            ))}
          </List>
        </VStack>
      </Box>
    </ChakraProvider>
  );
};

export default MigraineTracker;
