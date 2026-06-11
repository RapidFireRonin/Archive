import React, { useState } from 'react';
import { ChakraProvider, Box, VStack, Heading, Input, Button, Text, List, ListItem } from '@chakra-ui/react';

const GlucoseCalculator = () => {
  const [food, setFood] = useState('');
  const [carbs, setCarbs] = useState('');
  const [currentGlucose, setCurrentGlucose] = useState('');
  const [mealList, setMealList] = useState([]);
  const [estimatedGlucose, setEstimatedGlucose] = useState(null);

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
      const glucoseIncrease = totalCarbs / 4; // Assuming 1g of carbs increases glucose by 0.25 mmol/L
      const estimated = parseFloat(currentGlucose) + glucoseIncrease;
      setEstimatedGlucose(estimated.toFixed(1));
    }
  };

  return (
    <ChakraProvider>
      <Box maxWidth="500px" margin="auto" padding={5}>
        <VStack spacing={4} align="stretch">
          <Heading as="h1" size="xl" textAlign="center">Glucose Calculator</Heading>
          
          <Input 
            placeholder="Current glucose level (mmol/L)"
            value={currentGlucose}
            onChange={(e) => setCurrentGlucose(e.target.value)}
            type="number"
          />
          
          <Input 
            placeholder="Food item"
            value={food}
            onChange={(e) => setFood(e.target.value)}
          />
          
          <Input 
            placeholder="Carbs (g)"
            value={carbs}
            onChange={(e) => setCarbs(e.target.value)}
            type="number"
          />
          
          <Button colorScheme="blue" onClick={addMeal}>Add Food</Button>
          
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
        </VStack>
      </Box>
    </ChakraProvider>
  );
};

export default GlucoseCalculator;

{/* 
To run this code:

1. Make sure you have Node.js installed on your computer.

2. Create a new React project using Create React App:
   npx create-react-app glucose-calculator
   cd glucose-calculator

3. Install required dependencies:
   npm install @chakra-ui/react @emotion/react @emotion/styled framer-motion

4. Replace the contents of src/App.js with this code.

5. In src/index.js, make sure to wrap the App component with ChakraProvider:

   import React from 'react';
   import ReactDOM from 'react-dom';
   import { ChakraProvider } from '@chakra-ui/react';
   import App from './App';

   ReactDOM.render(
     <React.StrictMode>
       <ChakraProvider>
         <App />
       </ChakraProvider>
     </React.StrictMode>,
     document.getElementById('root')
   );

6. Run the app:
   npm start

The app should now be running on http://localhost:3000
*/}

