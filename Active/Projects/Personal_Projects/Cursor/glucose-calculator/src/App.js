import React, { useState, useEffect } from 'react';
import { ChakraProvider, Box, VStack, HStack, Heading, Input, Button, Text, List, ListItem, Select, useToast } from '@chakra-ui/react';
import { Chart as ChartJS, CategoryScale, LinearScale, PointElement, LineElement, Title, Tooltip, Legend } from 'chart.js';
import { Line } from 'react-chartjs-2';
import { foodDatabase } from './foodDatabase';

ChartJS.register(CategoryScale, LinearScale, PointElement, LineElement, Title, Tooltip, Legend);

// ... rest of your component code Title, Tooltip, Legend);

const GlucoseCalculator = () => {
  const [food, setFood] = useState('');
  const [carbs, setCarbs] = useState('');
  const [currentGlucose, setCurrentGlucose] = useState('');
  const [insulinDose, setInsulinDose] = useState('');
  const [mealList, setMealList] = useState([]);
  const [glucoseHistory, setGlucoseHistory] = useState([]);
  const [estimatedGlucose, setEstimatedGlucose] = useState(null);
  const [userProfile, setUserProfile] = useState({ insulinSensitivity: 2, carbRatio: 10 });
  const toast = useToast();

  useEffect(() => {
    // Load user profile and glucose history from local storage
    const savedProfile = localStorage.getItem('userProfile');
    const savedHistory = localStorage.getItem('glucoseHistory');
    if (savedProfile) setUserProfile(JSON.parse(savedProfile));
    if (savedHistory) setGlucoseHistory(JSON.parse(savedHistory));
  }, []);

  const addMeal = () => {
    if (food && carbs) {
      setMealList([...mealList, { food, carbs: parseFloat(carbs) }]);
      setFood('');
      setCarbs('');
    }
  };

  const calculateGlucose = () => {
    if (currentGlucose && mealList.length > 0) {
      const totalCarbs = mealList.reduce((sum, meal) => sum + meal.carbs, 0);
      const glucoseIncrease = totalCarbs / userProfile.carbRatio;
      const insulinEffect = insulinDose * userProfile.insulinSensitivity;
      const estimated = parseFloat(currentGlucose) + glucoseIncrease - insulinEffect;
      setEstimatedGlucose(estimated.toFixed(1));
      
      const newHistory = [...glucoseHistory, { time: new Date().toLocaleTimeString(), glucose: estimated }];
      setGlucoseHistory(newHistory);
      localStorage.setItem('glucoseHistory', JSON.stringify(newHistory));

      toast({
        title: "Calculation Complete",
        description: `Estimated glucose: ${estimated.toFixed(1)} mmol/L`,
        status: "success",
        duration: 3000,
        isClosable: true,
      });
    }
  };

  const chartData = {
    labels: glucoseHistory.map(entry => entry.time),
    datasets: [
      {
        label: 'Glucose Level',
        data: glucoseHistory.map(entry => entry.glucose),
        borderColor: 'rgb(75, 192, 192)',
        tension: 0.1
      }
    ]
  };

  return (
    <ChakraProvider>
      <Box maxWidth="800px" margin="auto" padding={5}>
        <VStack spacing={4} align="stretch">
          <Heading as="h1" size="xl" textAlign="center">Advanced Glucose Calculator</Heading>
          
          <HStack>
            <Input 
              placeholder="Current glucose level (mmol/L)"
              value={currentGlucose}
              onChange={(e) => setCurrentGlucose(e.target.value)}
              type="number"
            />
            <Input 
              placeholder="Insulin dose (units)"
              value={insulinDose}
              onChange={(e) => setInsulinDose(e.target.value)}
              type="number"
            />
          </HStack>
          
          <HStack>
            <Select 
              placeholder="Select food"
              value={food}
              onChange={(e) => {
                setFood(e.target.value);
                setCarbs(foodDatabase[e.target.value] || '');
              }}
            >
              {Object.keys(foodDatabase).map(item => (
                <option key={item} value={item}>{item}</option>
              ))}
            </Select>
            <Input 
              placeholder="Carbs (g)"
              value={carbs}
              onChange={(e) => setCarbs(e.target.value)}
              type="number"
            />
            <Button colorScheme="blue" onClick={addMeal}>Add Food</Button>
          </HStack>
          
          <List spacing={2}>
            {mealList.map((meal, index) => (
              <ListItem key={index}>
                {meal.food}: {meal.carbs}g carbs
              </ListItem>
            ))}
          </List>
          
          <Button colorScheme="green" onClick={calculateGlucose}>Calculate Estimated Glucose</Button>
          
          {estimatedGlucose && (
            <Text fontSize="xl" fontWeight="bold" textAlign="center">
              Estimated Glucose: {estimatedGlucose} mmol/L
            </Text>
          )}

          <Box height="300px">
            <Line data={chartData} options={{ maintainAspectRatio: false }} />
          </Box>
        </VStack>
      </Box>
    </ChakraProvider>
  );
};

export default GlucoseCalculator;