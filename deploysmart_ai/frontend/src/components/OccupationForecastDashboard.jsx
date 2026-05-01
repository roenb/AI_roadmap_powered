import React from 'react';
import { VStack, Box, Heading, Text, Switch, FormControl, FormLabel, Slider, SliderTrack, SliderFilledTrack, SliderThumb, Button, Badge } from '@chakra-ui/react';
import { useVOS } from './vos/VOSEngine';

const OccupationForecastDashboard = () => {
  const { magnification, setMagnification, stageRank, setStageRank, backProp, setBackProp } = useVOS();

  return (
    <VStack spacing={10} align="stretch" w="full" p={10}>
      <Box className="vos-glass" p={8} border="2px solid" borderColor={backProp ? "brand.neonPink" : "whiteAlpha.300"}>
        <VStack spacing={8} align="stretch">
          <Heading size="lg" className="font-burst">BRAIN_ENGINE_v5</Heading>
          
          {/* MECHANICAL TOGGLE FOR BACK-PROPAGATION */}
          <FormControl display="flex" alignItems="center" justifyContent="space-between" p={4} bg="whiteAlpha.100" borderRadius="xl">
            <FormLabel htmlFor="backprop-mode" mb="0" fontSize="sm" fontWeight="bold">
              NEURAL BACK-PROPAGATION {backProp ? <Badge colorScheme="red" ml={2}>ACTIVE</Badge> : <Badge ml={2}>STANDBY</Badge>}
            </FormLabel>
            <Switch 
              id="backprop-mode" 
              colorScheme="red" 
              isChecked={backProp} 
              onChange={(e) => setBackProp(e.target.checked)} 
            />
          </FormControl>

          <Box>
            <Text fontSize="xs" mb={4} opacity={0.6}>TIMELINE MAGNIFICATION ({(magnification * (backProp ? 1.5 : 1)).toFixed(1)}x)</Text>
            <Slider min={1} max={108} value={magnification} onChange={setMagnification}>
              <SliderTrack bg="whiteAlpha.200">
                <SliderFilledTrack bg="brand.neonPink" />
              </SliderTrack>
              <SliderThumb boxSize={6} bg="brand.neonPink" />
            </Slider>
          </Box>

          <Button variant="redPill" h="60px" fontSize="md" isDisabled={!backProp}>
            {backProp ? "SYNC NEURAL STATE" : "BACK-PROPAGATION REQUIRED"}
          </Button>
        </VStack>
      </Box>
    </VStack>
  );
};

export default OccupationForecastDashboard;