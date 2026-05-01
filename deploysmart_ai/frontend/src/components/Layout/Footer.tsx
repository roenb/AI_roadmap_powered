import React from 'react';
import { Box, Container, Stack, Text, Link, SimpleGrid, useColorModeValue } from '@chakra-ui/react';

const Footer = () => {
  const bg = useColorModeValue('gray.50', 'black');
  const color = useColorModeValue('gray.700', 'gray.400');

  return (
    <Box bg={bg} color={color} borderTop="1px solid" borderColor="whiteAlpha.200">
      <Container as={Stack} maxW={'6xl'} py={10}>
        <SimpleGrid columns={{ base: 1, sm: 2, md: 4 }} spacing={8}>
          <Stack align={'flex-start'}>
            <Text fontWeight={'500'} fontSize={'lg'} mb={2} color="white">Product</Text>
            <Link href={'/roadmap/history'}>Roadmap</Link>
            <Link href={'/features'}>Features</Link>
          </Stack>
          <Stack align={'flex-start'}>
            <Text fontWeight={'500'} fontSize={'lg'} mb={2} color="white">Legal</Text>
            <Link href={'/terms'}>Terms</Link>
            <Link href={'/privacy'}>Privacy</Link>
          </Stack>
        </SimpleGrid>
        <Box pt={10} textAlign="center">
          <Text fontSize={'sm'}>
            © {new Date().getFullYear()} DeploySmart AI. All rights reserved.
          </Text>
        </Box>
      </Container>
    </Box>
  );
};

export default Footer;