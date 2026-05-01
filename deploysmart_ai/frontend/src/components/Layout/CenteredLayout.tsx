import { Container, ContainerProps } from '@chakra-ui/react';

export default function CenteredLayout({
  children,
  maxW = { base: '95%', md: '80%', lg: '61.8%' },
  ...props
}: ContainerProps) {
  return (
    <Container maxW={maxW} mx="auto" px={{ base: 4, md: 6 }} py={{ base: 6, md: 10 }} {...props}>
      {children}
    </Container>
  );
}
