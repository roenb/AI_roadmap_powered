import React from 'react';
import { Box, Container, Heading, Text, VStack, Button, FormControl, FormLabel, Input, Textarea, useToast } from '@chakra-ui/react';
import PublicHeader from '../components/Layout/PublicHeader';
import Footer from '../components/Layout/Footer';
import { serverSideTranslations } from 'next-i18next/serverSideTranslations';
import { useTranslation } from 'next-i18next';

export default function ContactPage() {
  const { t } = useTranslation('common');
  const toast = useToast();

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    toast({ title: "Message Sent", status: "success", duration: 3000 });
  };

  return (
    <Box bg="black" minH="100vh" color="white">
      <PublicHeader />
      <Container maxW="container.md" py={20}>
        <VStack spacing={8} align="stretch">
          <Heading bgGradient="linear(to-r, cyan.400, purple.500)" bgClip="text">Contact Support</Heading>
          <Text color="gray.400">Have questions about the Enterprise Simulator? Reach out to our engineering team.</Text>
          
          <form onSubmit={handleSubmit}>
            <VStack spacing={4}>
              <FormControl isRequired>
                <FormLabel>Email Address</FormLabel>
                <Input type="email" borderColor="whiteAlpha.300" _hover={{ borderColor: 'cyan.500' }} />
              </FormControl>
              <FormControl isRequired>
                <FormLabel>Message</FormLabel>
                <Textarea borderColor="whiteAlpha.300" _hover={{ borderColor: 'cyan.500' }} rows={6} />
              </FormControl>
              <Button type="submit" colorScheme="cyan" w="full" mt={4}>Send Transmission</Button>
            </VStack>
          </form>
        </VStack>
      </Container>
      <Footer />
    </Box>
  );
}

export const getStaticProps = async ({ locale }: { locale: string }) => ({
  props: {
    ...(await serverSideTranslations(locale || 'en', ['common'])),
  },
});