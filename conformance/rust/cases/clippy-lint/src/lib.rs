#![warn(clippy::unwrap_used)]

pub fn parse_port(text: &str) -> u16 {
    text.parse::<u16>().unwrap()
}

pub fn double_count(count: u32) -> u32 {
    let copy = count.clone();
    copy * 2
}
