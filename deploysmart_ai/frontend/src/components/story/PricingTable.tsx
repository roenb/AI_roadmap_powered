import React from 'react';
import {
  Box,
  Button,
  Container,
  Flex,
  Heading,
  Icon,
  List,
  ListIcon,
  ListItem,
  Stack,
  Text,
  useColorModeValue,
} from '@chakra-ui/react';
import { FaCheckCircle } from 'react-icons/fa';
import { useJourney } from '../context/JourneyContext';

export const PricingTable = () => {
  // FIX: Destructure 'currentStage' instead of 'stage' to align with Context Type
  const { currentStage, advanceStage } = useJourney();

  const handleCta = (tierId: string) => {
    if (tierId === 'participant') {
      advanceStage();
    } else {
      // Standard payment redirect logic would go here
      window.open('https://buy.stripe.com/example', '_blank');
    }
  };

  return (
    <Box py={12} bg="black">
      <Container maxW={'7xl'}>
        <Stack
          as={Box}
          textAlign={'center'}
          spacing={{ base: 8, md: 10 }}
          py={{ base: 20, md: 28 }}>
          <Heading
            fontWeight={600}
            fontSize={{ base: '2xl', sm: '4xl', md: '6xl' }}
            lineHeight={'110%'} color="white">
            Choose Your <br />
            <Text as={'span'} color={'cyan.400'}>
              Evolution Path
            </Text>
          </Heading>
          <Text color={'gray.500'} maxW={'3xl'} mx="auto">
            Select the level of agentic integration required for your professional ecosystem.
          </Text>
        </Stack>

        <Flex flexWrap="wrap" justifyContent="center">
          <PriceWrapper>
            <Box py={4} px={12}>
              <Text fontWeight="500" fontSize="2xl" color="white">
                Participant
              </Text>
              <Stack direction="row" align="center" justify="center">
                <Text fontSize="3xl" fontWeight="600" color="white">$</Text>
                <Text fontSize="5xl" fontWeight="800" color="white">
                  0
                </Text>
                <Text color="gray.500">/forever</Text>
              </Stack>
            </Box>
            <VStack bg="gray.900" py={4} borderBottomRadius={'xl'}>
              <List spacing={3} textAlign="start" px={12}>
                <ListItem color="white">
                  <ListIcon as={FaCheckCircle} color="green.500" />
                  Basic Risk Forecast
                </ListItem>
                <ListItem color="white">
                  <ListIcon as={FaCheckCircle} color="green.500" />
                  Public Neural Story
                </ListItem>
              </List>
              <Box w="80%" pt={7}>
                <Button
                  w="full"
                  colorScheme="cyan"
                  variant="outline"
                  onClick={() => handleCta('participant')}
                >
                  Start Now
                </Button>
              </Box>
            </VStack>
          </PriceWrapper>
        </Flex>
      </Container>
    </Box>
  );
};

const PriceWrapper = ({ children }: { children: React.ReactNode }) => {
  return (
    <Box
      mb={4}
      shadow="base"
      borderWidth="1px"
      alignSelf={{ base: 'center', lg: 'flex-start' }}
      borderColor="whiteAlpha.200"
      borderRadius={'xl'}
      bg="gray.800"
    >
      {children}
    </Box>
  );
};

const VStack = ({ children, ...props }: any) => (
  <Stack direction="column" {...props}>
    {children}
  </Stack>
);